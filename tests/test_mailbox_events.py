"""Event-driven mode: one Graph message id in, at most one proposal out. Synthetic adapters only.

No call here reaches Microsoft Graph, Business Central or OpenAI.
"""

from __future__ import annotations

import sys
import threading
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from poc.authz import StaticListAuthorisation
from poc.graph_mail import GraphApiError
from poc.intake import ProcessedStore
from poc.mailbox_process import PipelineBusy, pipeline_lock, process_mailbox_message
from poc.mailbox_service import run_once

SALES = "sales.rep@example.test"
OUTSIDER = "someone@example.test"
MAILBOX = "quoteground@example.test"
MSG_ID = "graph-msg-0001"
INTERNET_ID = "<event-0001@example.test>"


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setenv("QUOTEGROUND_AUTH_MODE", "static")
    monkeypatch.setenv("QUOTEGROUND_APPROVED_SENDERS", SALES)
    monkeypatch.setenv("QUOTEGROUND_INTERNAL_DOMAINS", "example.test")
    monkeypatch.setenv("QUOTEGROUND_MAILBOX_ADDRESS", MAILBOX)
    monkeypatch.setenv("QUOTEGROUND_SEND_RETRY_LIMIT", "3")
    monkeypatch.delenv("QUOTEGROUND_MAILBOX_POLL", raising=False)


def _row(message_id: str = MSG_ID, *, sender: str = SALES, internet_id: str = INTERNET_ID, body: str | None = None) -> dict:
    return {
        "authenticated_sender": sender,
        "subject": "Fwd: lunch",
        "body": body if body is not None else "Thanks for lunch yesterday.",
        "mailbox_message_id": message_id,
        "internet_message_id": internet_id,
        "headers": {},
        "attachments": [],
    }


class FakeReceiver:
    def __init__(self, rows: dict[str, dict] | None = None, *, fail_with: GraphApiError | None = None):
        self.rows = dict(rows or {})
        self.fail_with = fail_with
        self.fetched: list[str] = []
        self.marked: list[str] = []

    def get_message(self, message_id: str) -> dict:
        self.fetched.append(message_id)
        if self.fail_with:
            raise self.fail_with
        if message_id not in self.rows:
            raise GraphApiError("get_message_failed", status_code=404)
        return dict(self.rows[message_id])

    def list_new_messages(self) -> list[dict]:
        return [dict(row) for mid, row in self.rows.items() if mid not in self.marked]

    def mark_processed(self, message_id: str) -> None:
        self.marked.append(message_id)


class FakeSender:
    def __init__(self, *, fail: bool = False):
        self.fail = fail
        self.sent: list[dict] = []
        self._lock = threading.Lock()

    def send_internal(self, *, to, subject, body, headers, attachments=None):
        if self.fail:
            raise RuntimeError("graph send failed")
        with self._lock:
            self.sent.append({"to": to, "subject": subject, "body": body})
        return "sent-id"


def _call(receiver, sender, store, *, message_id: str = MSG_ID, **kwargs):
    return process_mailbox_message(
        mailbox_message_id=message_id,
        receiver=receiver,
        sender=sender,
        authorizer=StaticListAuthorisation(frozenset({SALES})),
        store=store,
        **kwargs,
    )


def _bc_must_not_run(_numbers):
    raise AssertionError("Business Central must not be queried")


def test_new_message_sends_one_internal_review_and_marks_read():
    receiver, sender = FakeReceiver({MSG_ID: _row()}), FakeSender()
    result = _call(receiver, sender, ProcessedStore(memory=set()))
    assert result["status"] == "internal_email_sent"
    assert result["internal_email_sent"] is True
    assert result["already_processed"] is False
    assert result["retryable"] is False
    assert result["send_to_customer"] is False
    assert [mail["to"] for mail in sender.sent] == [SALES]
    assert receiver.marked == [MSG_ID]
    assert receiver.fetched == [MSG_ID]


def test_same_message_twice_produces_one_proposal():
    receiver, sender = FakeReceiver({MSG_ID: _row()}), FakeSender()
    store = ProcessedStore(memory=set())
    first = _call(receiver, sender, store)
    second = _call(receiver, sender, store)
    assert first["status"] == "internal_email_sent"
    assert second["status"] == "duplicate_skipped"
    assert second["already_processed"] is True
    assert second["internal_email_sent"] is False
    assert second["retryable"] is False
    assert len(sender.sent) == 1


def test_same_internet_message_with_another_graph_id_is_still_a_duplicate():
    rows = {MSG_ID: _row(), "graph-msg-moved": _row("graph-msg-moved")}
    receiver, sender = FakeReceiver(rows), FakeSender()
    store = ProcessedStore(memory=set())
    _call(receiver, sender, store)
    again = _call(receiver, sender, store, message_id="graph-msg-moved")
    assert again["status"] == "duplicate_skipped"
    assert len(sender.sent) == 1


def test_duplicate_does_not_query_business_central_or_send():
    receiver, sender = FakeReceiver({MSG_ID: _row(body="Please quote 2 desks (1896-S).")}), FakeSender()
    store = ProcessedStore(memory=set())
    store.remember(f"iid:{INTERNET_ID}")
    result = _call(receiver, sender, store, bc_lookup=_bc_must_not_run)
    assert result["status"] == "duplicate_skipped"
    assert sender.sent == []
    assert receiver.marked == [MSG_ID], "a duplicate is still marked read so the unread sweep drains"


class SlowSeenStore(ProcessedStore):
    """Widens the check-then-remember window so a missing lock shows up reliably."""

    def seen(self, key: str) -> bool:
        answer = super().seen(key)
        time.sleep(0.05)
        return answer


def test_concurrent_requests_for_one_message_send_once():
    receiver, sender = FakeReceiver({MSG_ID: _row()}), FakeSender()
    store = SlowSeenStore(memory=set())
    results: list[dict] = []

    def worker():
        results.append(_call(receiver, sender, store))

    threads = [threading.Thread(target=worker) for _ in range(6)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    statuses = sorted(item["status"] for item in results)
    assert statuses == ["duplicate_skipped"] * 5 + ["internal_email_sent"]
    assert len(sender.sent) == 1


def test_poll_then_event_and_event_then_poll_send_once():
    receiver, sender = FakeReceiver({MSG_ID: _row()}), FakeSender()
    store = ProcessedStore(memory=set())
    polled = run_once(
        receiver=receiver,
        sender=sender,
        authorizer=StaticListAuthorisation(frozenset({SALES})),
        store=store,
    )
    assert [item["status"] for item in polled] == ["internal_email_sent"]
    event = _call(receiver, sender, store)
    assert event["status"] == "duplicate_skipped"
    assert len(sender.sent) == 1

    other = FakeReceiver({"graph-msg-0002": _row("graph-msg-0002", internet_id="<event-0002@example.test>")})
    other_sender = FakeSender()
    other_store = ProcessedStore(memory=set())
    first = _call(other, other_sender, other_store, message_id="graph-msg-0002")
    polled_after = run_once(
        receiver=other,
        sender=other_sender,
        authorizer=StaticListAuthorisation(frozenset({SALES})),
        store=other_store,
    )
    assert first["status"] == "internal_email_sent"
    assert polled_after == []
    assert len(other_sender.sent) == 1


def test_unauthorised_sender_is_rejected_without_bc_or_send():
    receiver = FakeReceiver({MSG_ID: _row(sender=OUTSIDER, body="Please quote 2 desks (1896-S).")})
    sender = FakeSender()
    result = _call(receiver, sender, ProcessedStore(memory=set()), bc_lookup=_bc_must_not_run)
    assert result["status"] == "sender_rejected"
    assert result["internal_email_sent"] is False
    assert result["retryable"] is False
    assert sender.sent == []


def test_unknown_message_is_a_terminal_not_found():
    receiver, sender = FakeReceiver({}), FakeSender()
    result = _call(receiver, sender, ProcessedStore(memory=set()), message_id="graph-msg-missing")
    assert result["status"] == "message_not_found"
    assert result["retryable"] is False
    assert sender.sent == []


@pytest.mark.parametrize("code", [429, 500, 503, None])
def test_graph_fetch_failure_is_retryable_and_leaves_no_state(code):
    receiver = FakeReceiver({MSG_ID: _row()}, fail_with=GraphApiError("get_message_failed", status_code=code))
    store = ProcessedStore(memory=set())
    result = _call(receiver, FakeSender(), store)
    assert result["status"] == "technical_failure"
    assert result["error_category"] == "graph_fetch_failed"
    assert result["retryable"] is True
    assert store.memory == set()


def test_graph_forbidden_is_not_retried_forever():
    receiver = FakeReceiver({MSG_ID: _row()}, fail_with=GraphApiError("get_message_failed", status_code=403))
    result = _call(receiver, FakeSender(), ProcessedStore(memory=set()))
    assert result["status"] == "technical_failure"
    assert result["retryable"] is False


def test_empty_message_id_is_invalid():
    result = process_mailbox_message(mailbox_message_id="  ", receiver=FakeReceiver(), sender=FakeSender())
    assert result["status"] == "invalid_request"
    assert result["retryable"] is False


def test_wrong_mailbox_is_rejected_before_any_graph_call():
    receiver = FakeReceiver({MSG_ID: _row()})
    result = _call(receiver, FakeSender(), ProcessedStore(memory=set()), mailbox="other@example.test")
    assert result["status"] == "sender_rejected"
    assert result["error_category"] == "wrong_mailbox"
    assert receiver.fetched == []


def test_matching_mailbox_is_accepted_case_insensitively():
    receiver = FakeReceiver({MSG_ID: _row()})
    result = _call(receiver, FakeSender(), ProcessedStore(memory=set()), mailbox=MAILBOX.upper())
    assert result["status"] == "internal_email_sent"


def test_unconfigured_mailbox_fails_closed(monkeypatch):
    monkeypatch.setenv("QUOTEGROUND_MAILBOX_ADDRESS", "")
    monkeypatch.setenv("GRAPH_TENANT_ID", "")
    monkeypatch.setenv("GRAPH_CLIENT_ID", "")
    monkeypatch.setenv("GRAPH_CLIENT_SECRET", "")
    result = process_mailbox_message(mailbox_message_id=MSG_ID, store=ProcessedStore(memory=set()))
    assert result["status"] == "technical_failure"
    assert result["error_category"] == "mailbox_not_configured"
    assert result["retryable"] is False


def test_send_failure_is_retryable_then_bounded():
    receiver, sender = FakeReceiver({MSG_ID: _row()}), FakeSender(fail=True)
    store = ProcessedStore(memory=set())
    first = _call(receiver, sender, store)
    assert first["status"] == "internal_email_failed"
    assert first["error_category"] == "graph_send_failed"
    assert first["retryable"] is True
    assert receiver.marked == []

    second = _call(receiver, sender, store)
    assert second["retryable"] is True
    third = _call(receiver, sender, store)
    assert third["status"] == "internal_email_failed"
    assert third["error_category"] == "send_retries_exhausted"
    assert third["retryable"] is False
    assert receiver.marked == []

    fourth = _call(receiver, FakeSender(), store)
    assert fourth["status"] == "duplicate_skipped"
    assert receiver.marked == [MSG_ID]


def test_recovery_after_a_failed_send_produces_exactly_one_proposal():
    receiver, store = FakeReceiver({MSG_ID: _row()}), ProcessedStore(memory=set())
    failed = _call(receiver, FakeSender(fail=True), store)
    assert failed["retryable"] is True
    sender = FakeSender()
    ok = _call(receiver, sender, store)
    again = _call(receiver, sender, store)
    assert ok["status"] == "internal_email_sent"
    assert again["status"] == "duplicate_skipped"
    assert len(sender.sent) == 1


def test_pipeline_crash_is_retryable_then_bounded(monkeypatch):
    def boom(*_args, **_kwargs):
        raise RuntimeError("pipeline exploded")

    monkeypatch.setattr("poc.mailbox_process.process_message", boom)
    receiver, sender = FakeReceiver({MSG_ID: _row()}), FakeSender()
    store = ProcessedStore(memory=set())
    results = [_call(receiver, sender, store) for _ in range(3)]
    assert [item["retryable"] for item in results] == [True, True, False]
    assert all(item["status"] == "technical_failure" for item in results)
    assert results[-1]["error_category"] == "processing_retries_exhausted"
    assert sender.sent == []
    assert store.attempts(f"iid:{INTERNET_ID}") == 3


def test_pipeline_crash_after_intake_forgets_the_id_so_a_retry_can_run(monkeypatch):
    calls = {"n": 0}
    from poc.pipeline import process_message as real_process

    def flaky(message, **kwargs):
        calls["n"] += 1
        kwargs["store"].remember(message.duplicate_key)
        if calls["n"] == 1:
            raise RuntimeError("transient")
        kwargs["store"].forget(message.duplicate_key)
        return real_process(message, **kwargs)

    monkeypatch.setattr("poc.mailbox_process.process_message", flaky)
    receiver, sender = FakeReceiver({MSG_ID: _row()}), FakeSender()
    store = ProcessedStore(memory=set())
    first = _call(receiver, sender, store)
    assert first["retryable"] is True
    assert store.seen(f"iid:{INTERNET_ID}") is False
    second = _call(receiver, sender, store)
    assert second["status"] == "internal_email_sent"
    assert len(sender.sent) == 1


def test_response_never_carries_bodies_or_recipients():
    receiver = FakeReceiver({MSG_ID: _row(body="confidential customer text")})
    result = _call(receiver, FakeSender(), ProcessedStore(memory=set()))
    text = repr(result)
    assert "confidential customer text" not in text
    assert SALES not in text
    assert set(result) == {
        "status",
        "mailbox_message_id",
        "already_processed",
        "internal_email_sent",
        "retryable",
        "error_category",
        "send_to_customer",
        "human_must_review_before_send",
    }


def test_busy_pipeline_returns_a_retryable_status_instead_of_blocking(monkeypatch):
    monkeypatch.setenv("QUOTEGROUND_EVENT_LOCK_WAIT_SECONDS", "0")
    receiver, sender = FakeReceiver({MSG_ID: _row()}), FakeSender()
    with pipeline_lock(timeout=1):
        result = _call(receiver, sender, ProcessedStore(memory=set()))
    assert result["status"] == "processing_in_progress"
    assert result["retryable"] is True
    assert sender.sent == []
    assert receiver.fetched == []


def test_pipeline_lock_raises_when_held():
    with pipeline_lock(timeout=1):
        with pytest.raises(PipelineBusy):
            with pipeline_lock(timeout=0):
                pass

"""Send failure must not mark the mailbox message read; retries are bounded."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from poc.authz import StaticListAuthorisation
from poc.intake import ProcessedStore
from poc.mailbox_service import run_once

SALES = "sales.rep@example.test"
MAILBOX = "quoteground@example.test"
KEY = "iid:<retry@test>"


@pytest.fixture(autouse=True)
def _auth_env(monkeypatch, tmp_path):
    monkeypatch.setenv("QUOTEGROUND_AUTH_MODE", "static")
    monkeypatch.setenv("QUOTEGROUND_APPROVED_SENDERS", SALES)
    monkeypatch.setenv("QUOTEGROUND_INTERNAL_DOMAINS", "example.test")
    monkeypatch.setenv("QUOTEGROUND_MAILBOX_ADDRESS", MAILBOX)
    monkeypatch.setenv("QUOTEGROUND_MAILBOX_POLL", "true")
    monkeypatch.setenv("QUOTEGROUND_SEND_RETRY_LIMIT", "2")
    monkeypatch.setenv("QUOTEGROUND_PROCESSED_STORE", str(tmp_path / "ids.json"))


def _message() -> dict:
    return {
        "authenticated_sender": SALES,
        "subject": "Fwd",
        "body": "Thanks for lunch yesterday.",
        "mailbox_message_id": "graph-1",
        "internet_message_id": "<retry@test>",
        "headers": {},
        "attachments": [],
        "mailbox": MAILBOX,
    }


class RepeatRecv:
    def __init__(self, message: dict):
        self.message = message
        self.marked: list[str] = []
        self.events: list[str] = []

    def list_new_messages(self):
        if self.message["mailbox_message_id"] in self.marked:
            return []
        return [dict(self.message)]

    def mark_processed(self, message_id: str) -> None:
        self.events.append("mark")
        self.marked.append(message_id)


class BoomSend:
    def __init__(self):
        self.calls = 0

    def send_internal(self, **kwargs):
        self.calls += 1
        raise RuntimeError("graph send failed")


class CountingSend:
    def __init__(self, events: list[str]):
        self.calls = 0
        self.events = events

    def send_internal(self, **kwargs):
        self.calls += 1
        self.events.append("send")
        return "graph-out-1"


def _run(**kwargs):
    return run_once(
        authorizer=StaticListAuthorisation(frozenset({SALES})),
        bc_lookup=lambda _n: (_ for _ in ()).throw(AssertionError("bc should not be queried")),
        drafter=lambda *_a, **_k: (_ for _ in ()).throw(AssertionError("drafter should not run")),
        store=None,
        **kwargs,
    )


def test_send_failure_does_not_mark_read_and_stops_after_limit():
    recv = RepeatRecv(_message())
    send = BoomSend()
    first = _run(receiver=recv, sender=send)
    assert first[0]["status"] == "internal_email_failed"
    assert recv.marked == []
    store = ProcessedStore(path=default_path())
    assert store.seen(KEY) is False
    assert store.attempts(KEY) == 1

    second = _run(receiver=recv, sender=send)
    assert second[0]["status"] == "internal_email_failed"
    assert second[0]["audit"]["error_category"] == "send_retries_exhausted"
    assert recv.marked == []
    assert send.calls == 2
    assert ProcessedStore(path=default_path()).seen(KEY) is True

    third = _run(receiver=recv, sender=send)
    assert third[0]["status"] == "duplicate_skipped"
    assert send.calls == 2
    assert recv.marked == ["graph-1"]


def test_sent_id_is_stored_before_mark_read_so_a_restart_does_not_resend():
    events: list[str] = []
    recv = RepeatRecv(_message())
    original_mark = recv.mark_processed

    def mark_then_fail(message_id: str) -> None:
        assert ProcessedStore(path=default_path()).seen(KEY) is True
        events.append("mark")
        raise RuntimeError("mark read failed")

    recv.mark_processed = mark_then_fail
    send = CountingSend(events)
    _run(receiver=recv, sender=send)
    assert events == ["send", "mark"]
    assert send.calls == 1

    recv.mark_processed = original_mark
    send2 = CountingSend([])
    again = _run(receiver=recv, sender=send2)
    assert send2.calls == 0
    assert again[0]["status"] == "duplicate_skipped"
    assert recv.marked == ["graph-1"]


def test_guard_rejection_is_terminal(monkeypatch):
    monkeypatch.setattr(
        "poc.mailbox_service.validate_outgoing",
        lambda **_kwargs: (False, "recipient_is_customer"),
    )
    recv = RepeatRecv(_message())
    send = BoomSend()
    result = _run(receiver=recv, sender=send)
    assert result[0]["status"] == "internal_email_failed"
    assert result[0]["audit"]["error_category"] == "recipient_is_customer"
    assert send.calls == 0
    assert recv.marked == ["graph-1"]
    assert ProcessedStore(path=default_path()).seen(KEY) is True
    assert _run(receiver=recv, sender=send) == []
    assert send.calls == 0


def test_run_once_without_store_uses_the_file_store():
    recv = RepeatRecv(_message())
    send = CountingSend([])
    _run(receiver=recv, sender=send)
    assert send.calls == 1
    assert ProcessedStore(path=default_path()).seen(KEY) is True


def default_path() -> Path:
    import os

    return Path(os.environ["QUOTEGROUND_PROCESSED_STORE"])

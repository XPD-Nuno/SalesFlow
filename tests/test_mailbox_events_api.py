"""POST /process-mailbox-message: shared key, idempotent per message, poll-once still works.

Graph, Business Central and OpenAI are replaced by in-memory fakes.
"""

from __future__ import annotations

import sys
import threading
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from mvp.api import app
from poc.authz import StaticListAuthorisation
from poc.graph_mail import GraphApiError

SALES = "sales.rep@example.test"
MAILBOX = "quoteground@example.test"
KEY = "test-api-key"
SECRET = "super-secret-value"
MSG_ID = "graph-msg-0001"
BODY_TEXT = "confidential customer text"


class FakeReceiver:
    def __init__(self, rows: dict[str, dict]):
        self.rows = rows
        self.marked: list[str] = []

    def get_message(self, message_id: str) -> dict:
        if message_id not in self.rows:
            raise GraphApiError("get_message_failed", status_code=404)
        return dict(self.rows[message_id])

    def list_new_messages(self) -> list[dict]:
        return [dict(row) for mid, row in self.rows.items() if mid not in self.marked]

    def mark_processed(self, message_id: str) -> None:
        self.marked.append(message_id)


class FakeSender:
    def __init__(self):
        self.sent: list[dict] = []
        self._lock = threading.Lock()

    def send_internal(self, *, to, subject, body, headers, attachments=None):
        with self._lock:
            self.sent.append({"to": to, "subject": subject})
        return "sent-id"


def _row(message_id: str = MSG_ID) -> dict:
    return {
        "authenticated_sender": SALES,
        "subject": "Fwd: lunch",
        "body": BODY_TEXT,
        "mailbox_message_id": message_id,
        "internet_message_id": f"<{message_id}@example.test>",
        "headers": {},
        "attachments": [],
    }


@pytest.fixture
def graph(monkeypatch):
    receiver = FakeReceiver({MSG_ID: _row()})
    sender = FakeSender()
    monkeypatch.setenv("SALESFLOW_API_KEY", KEY)
    monkeypatch.setenv("QUOTEGROUND_AUTH_MODE", "static")
    monkeypatch.setenv("QUOTEGROUND_APPROVED_SENDERS", SALES)
    monkeypatch.setenv("QUOTEGROUND_INTERNAL_DOMAINS", "example.test")
    monkeypatch.setenv("QUOTEGROUND_MAILBOX_ADDRESS", MAILBOX)
    monkeypatch.setenv("GRAPH_TENANT_ID", "tenant-test")
    monkeypatch.setenv("GRAPH_CLIENT_ID", "client-test")
    monkeypatch.setenv("GRAPH_CLIENT_SECRET", SECRET)
    monkeypatch.setattr("poc.mailbox_process.GraphReceiver", lambda _adapter: receiver)
    monkeypatch.setattr("poc.mailbox_process.GraphSender", lambda _adapter: sender)
    monkeypatch.setattr(
        "poc.mailbox_process.build_authorisation_provider",
        lambda *_a, **_k: StaticListAuthorisation(frozenset({SALES})),
    )
    monkeypatch.setattr("poc.mailbox_service.GraphReceiver", lambda _adapter: receiver)
    monkeypatch.setattr("poc.mailbox_service.GraphSender", lambda _adapter: sender)
    monkeypatch.setattr("poc.mailbox_service.GraphMailAdapter", lambda: object())
    monkeypatch.setattr(
        "poc.mailbox_service.build_authorisation_provider",
        lambda *_a, **_k: StaticListAuthorisation(frozenset({SALES})),
    )
    monkeypatch.setattr("poc.mailbox_process.GraphMailAdapter", lambda: object())
    return TestClient(app), receiver, sender


def _post(client, body: dict, key: str | None = KEY):
    headers = {"X-SalesFlow-Key": key} if key is not None else {}
    return client.post("/process-mailbox-message", headers=headers, json=body)


def test_endpoint_requires_the_shared_key(graph):
    client, receiver, sender = graph
    assert _post(client, {"mailbox_message_id": MSG_ID}, key=None).status_code == 401
    wrong = _post(client, {"mailbox_message_id": MSG_ID}, key="wrong-key")
    assert wrong.status_code == 401
    assert "wrong-key" not in wrong.text
    assert sender.sent == []


def test_endpoint_fails_closed_when_the_key_is_unset(graph, monkeypatch):
    client, _receiver, sender = graph
    monkeypatch.delenv("SALESFLOW_API_KEY", raising=False)
    assert _post(client, {"mailbox_message_id": MSG_ID}, key="anything").status_code == 401
    assert sender.sent == []


def test_same_message_posted_twice_creates_one_proposal(graph):
    client, receiver, sender = graph
    first = _post(client, {"mailbox_message_id": MSG_ID})
    second = _post(client, {"mailbox_message_id": MSG_ID})
    assert first.status_code == second.status_code == 200
    assert first.json()["status"] == "internal_email_sent"
    assert first.json()["already_processed"] is False
    assert second.json()["status"] == "duplicate_skipped"
    assert second.json()["already_processed"] is True
    assert len(sender.sent) == 1
    assert sender.sent[0]["to"] == SALES
    assert receiver.marked == [MSG_ID, MSG_ID]


def test_response_is_status_only(graph):
    client, _receiver, _sender = graph
    response = _post(client, {"mailbox_message_id": MSG_ID})
    assert BODY_TEXT not in response.text
    assert SALES not in response.text
    assert SECRET not in response.text
    body = response.json()
    assert body["send_to_customer"] is False
    assert body["human_must_review_before_send"] is True
    assert body["mailbox_message_id"] == MSG_ID


def test_unknown_message_is_reported_not_retried(graph):
    client, _receiver, sender = graph
    response = _post(client, {"mailbox_message_id": "graph-msg-unknown"})
    assert response.status_code == 200
    assert response.json()["status"] == "message_not_found"
    assert response.json()["retryable"] is False
    assert sender.sent == []


def test_missing_message_id_is_a_validation_error(graph):
    client, _receiver, _sender = graph
    assert _post(client, {}).status_code == 422
    assert _post(client, {"mailbox_message_id": ""}).status_code == 422


def test_wrong_mailbox_is_refused(graph):
    client, _receiver, sender = graph
    response = _post(client, {"mailbox_message_id": MSG_ID, "mailbox": "other@example.test"})
    assert response.json()["status"] == "sender_rejected"
    assert response.json()["error_category"] == "wrong_mailbox"
    assert sender.sent == []


def test_unconfigured_mailbox_fails_closed(graph, monkeypatch):
    client, _receiver, sender = graph
    monkeypatch.setenv("QUOTEGROUND_MAILBOX_ADDRESS", "")
    monkeypatch.setattr("poc.mailbox_process.GraphReceiver", lambda _adapter: pytest.fail("no Graph call"))
    response = _post(client, {"mailbox_message_id": MSG_ID})
    assert response.json()["status"] == "technical_failure"
    assert response.json()["error_category"] == "mailbox_not_configured"
    assert sender.sent == []


def test_poll_once_still_works_and_shares_dedupe_with_the_event_path(graph):
    client, receiver, sender = graph
    polled = client.post("/poll-once", headers={"X-SalesFlow-Key": KEY})
    assert polled.status_code == 200
    assert [row["status"] for row in polled.json()] == ["internal_email_sent"]
    event = _post(client, {"mailbox_message_id": MSG_ID})
    assert event.json()["status"] == "duplicate_skipped"
    assert len(sender.sent) == 1


def test_event_then_poll_once_does_not_repeat_the_proposal(graph):
    client, receiver, sender = graph
    assert _post(client, {"mailbox_message_id": MSG_ID}).json()["status"] == "internal_email_sent"
    polled = client.post("/poll-once", headers={"X-SalesFlow-Key": KEY})
    assert polled.json() == []
    assert len(sender.sent) == 1


def test_poll_once_reports_overlap_while_an_event_holds_the_pipeline(graph, monkeypatch):
    from poc.mailbox_process import pipeline_lock

    client, _receiver, sender = graph
    monkeypatch.setattr("mvp.api.pipeline_lock", lambda: pipeline_lock(timeout=0))
    with pipeline_lock(timeout=1):
        polled = client.post("/poll-once", headers={"X-SalesFlow-Key": KEY})
    assert polled.json() == [{"status": "poll_in_progress", "error_category": "overlap"}]
    assert sender.sent == []


def test_protected_routes_reject_missing_key():
    local = TestClient(app)
    for path in ("/process-mailbox-message", "/graph-subscription/renew", "/poll-once", "/draft"):
        assert local.post(path, json={}).status_code == 401

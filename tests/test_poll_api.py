"""Secured poll API: shared key, no mail bodies, no overlapping polls."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from mvp.api import _POLL_LOCK, app

SALES = "sales.rep@example.test"
KEY = "test-api-key"
SECRET = "super-secret-value"


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("SALESFLOW_API_KEY", KEY)
    monkeypatch.setenv("QUOTEGROUND_AUTH_MODE", "static")
    monkeypatch.setenv("QUOTEGROUND_APPROVED_SENDERS", SALES)
    monkeypatch.setenv("QUOTEGROUND_INTERNAL_DOMAINS", "example.test")
    monkeypatch.setenv("QUOTEGROUND_MAILBOX_ADDRESS", "quoteground@example.test")
    monkeypatch.setenv("QUOTEGROUND_MAILBOX_POLL", "true")
    monkeypatch.setenv("GRAPH_TENANT_ID", "tenant-test")
    monkeypatch.setenv("GRAPH_CLIENT_ID", "client-test")
    monkeypatch.setenv("GRAPH_CLIENT_SECRET", SECRET)
    monkeypatch.setenv("QUOTEGROUND_AUTH_MODE", "static")
    return TestClient(app)


def _auth(key: str = KEY) -> dict[str, str]:
    return {"X-SalesFlow-Key": key}


def test_health_is_open_and_hides_secrets(client):
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is True
    assert body["send_enabled"] is False
    assert body["csv_enabled"] is False
    assert SECRET not in response.text
    assert KEY not in response.text


def test_protected_routes_fail_closed_when_key_unset(monkeypatch):
    monkeypatch.delenv("SALESFLOW_API_KEY", raising=False)
    local = TestClient(app)
    for path in ("/draft", "/process-forward", "/poll-once"):
        response = local.post(path, headers={"X-SalesFlow-Key": "anything"}, json={})
        assert response.status_code == 401
        assert "anything" not in response.text


def test_wrong_key_is_rejected(client):
    response = client.post("/poll-once", headers=_auth("wrong-key"))
    assert response.status_code == 401
    assert "wrong-key" not in response.text
    assert SECRET not in response.text


def test_poll_once_returns_status_only_and_keeps_technical_failure(client, monkeypatch):
    monkeypatch.setattr(
        "mvp.api.run_once",
        lambda **_kwargs: [
            {
                "status": "internal_email_sent",
                "state": "internal_email_sent",
                "internal_email": {
                    "to": [SALES],
                    "subject": "QuoteGround review: secret subject",
                    "body": "full mailbox body must not leave the API",
                    "body_html": "<p>full mailbox body must not leave the API</p>",
                },
                "audit": {"final_status": "technical_failure", "error_category": "items:504"},
            }
        ],
    )
    response = client.post("/poll-once", headers=_auth())
    assert response.status_code == 200
    assert response.json() == [{"status": "technical_failure", "error_category": "items:504"}]
    assert "full mailbox body" not in response.text
    assert "secret subject" not in response.text
    assert SECRET not in response.text


def test_poll_once_does_not_overlap(client, monkeypatch):
    monkeypatch.setattr("mvp.api.run_once", lambda **_kwargs: [{"status": "idle", "audit": {}}])
    assert _POLL_LOCK.acquire(blocking=False)
    try:
        busy = client.post("/poll-once", headers=_auth())
    finally:
        _POLL_LOCK.release()
    assert busy.status_code == 200
    assert busy.json() == [{"status": "poll_in_progress", "error_category": "overlap"}]
    idle = client.post("/poll-once", headers=_auth())
    assert idle.status_code == 200
    assert idle.json() == [{"status": "idle", "error_category": None}]


def test_poll_once_fail_closed_when_mailbox_is_not_configured(client, monkeypatch):
    monkeypatch.setenv("QUOTEGROUND_MAILBOX_ADDRESS", "")
    called = {"n": 0}

    def _run_once(**_kwargs):
        called["n"] += 1
        return []

    monkeypatch.setattr("mvp.api.run_once", _run_once)
    response = client.post("/poll-once", headers=_auth())
    assert response.status_code == 200
    assert response.json() == [{"status": "technical_failure", "error_category": "mailbox_not_configured"}]
    assert called["n"] == 0
    assert SECRET not in response.text


def test_process_forward_returns_internal_draft_when_the_guard_passes(client):
    payload = {
        "authenticated_sender": SALES,
        "subject": "Fwd",
        "body": "Thanks for lunch yesterday.",
        "mailbox_message_id": "api-msg-ok",
        "internet_message_id": "<api-ok@test>",
        "mailbox": "quoteground@example.test",
    }
    response = client.post("/process-forward", headers=_auth(), json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "not_rfq"
    assert body["send_to_customer"] is False
    assert body["internal_email"]["to"] == [SALES]
    assert body["internal_email"]["cc"] == []
    assert body["internal_email"]["bcc"] == []


def test_process_forward_dedupes_and_applies_send_guard(client, monkeypatch):
    monkeypatch.setattr(
        "mvp.api.validate_outgoing",
        lambda **_kwargs: (False, "recipient_is_customer"),
    )
    payload = {
        "authenticated_sender": SALES,
        "subject": "Fwd",
        "body": "Thanks for lunch yesterday.",
        "mailbox_message_id": "api-msg-1",
        "internet_message_id": "<api-1@test>",
        "mailbox": "quoteground@example.test",
    }
    first = client.post("/process-forward", headers=_auth(), json=payload)
    assert first.status_code == 200
    body = first.json()
    assert body["status"] == "internal_email_failed"
    assert body["internal_email"] is None
    assert body["send_to_customer"] is False
    assert body["audit"]["error_category"] == "recipient_is_customer"
    assert "Thanks for lunch" not in first.text

    monkeypatch.setattr("mvp.api.validate_outgoing", lambda **_kwargs: (True, "ok"))
    second = client.post("/process-forward", headers=_auth(), json=payload)
    assert second.status_code == 200
    assert second.json()["status"] == "duplicate_skipped"
    assert second.json()["query_bc"] is False


def test_draft_requires_key_and_does_not_send_to_customer(client):
    denied = client.post("/draft", json={"rfq_text": "Thanks for lunch yesterday."})
    assert denied.status_code == 401
    allowed = client.post("/draft", headers=_auth(), json={"rfq_text": "Thanks for lunch yesterday."})
    assert allowed.status_code == 200
    assert allowed.json()["send_to_customer"] is False


def test_requirements_declare_httpx_for_the_api_client():
    text = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    assert "httpx" in text


def test_env_example_leaves_api_key_blank():
    for line in (ROOT / ".env.example").read_text(encoding="utf-8").splitlines():
        if line.startswith("SALESFLOW_API_KEY="):
            assert line.split("=", 1)[1].strip() == ""
            return
    raise AssertionError("SALESFLOW_API_KEY missing from .env.example")

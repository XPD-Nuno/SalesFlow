"""Graph change notifications (VPS mode): validation, clientState, background processing, renewal.

Graph itself is never called; the subscription client is an in-memory fake.
"""

from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from mvp.api import app
from poc.graph_notifications import (
    SUBSCRIPTION_MINUTES,
    NotificationsNotConfigured,
    SubscriptionError,
    ensure_subscription,
    parse_notifications,
)

MAILBOX = "quoteground@example.test"
KEY = "test-api-key"
STATE = "client-state-secret-0123456789"
URL = "https://salesflow.example.test/graph-notifications"
SECRET = "super-secret-value"
NOW = datetime(2026, 11, 2, 7, 0, 0, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setenv("SALESFLOW_API_KEY", KEY)
    monkeypatch.setenv("QUOTEGROUND_AUTH_MODE", "static")
    monkeypatch.setenv("QUOTEGROUND_MAILBOX_ADDRESS", MAILBOX)
    monkeypatch.setenv("GRAPH_TENANT_ID", "tenant-test")
    monkeypatch.setenv("GRAPH_CLIENT_ID", "client-test")
    monkeypatch.setenv("GRAPH_CLIENT_SECRET", SECRET)
    monkeypatch.setenv("GRAPH_NOTIFICATION_URL", URL)
    monkeypatch.setenv("GRAPH_NOTIFICATION_CLIENT_STATE", STATE)


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def processed(monkeypatch):
    calls: list[str] = []

    def fake(*, mailbox_message_id, **_kwargs):
        calls.append(mailbox_message_id)
        return {"status": "internal_email_sent"}

    monkeypatch.setattr("mvp.api.process_mailbox_message", fake)
    return calls


def _entry(message_id: str = "graph-msg-0001", **extra) -> dict:
    entry = {
        "subscriptionId": "sub-test",
        "clientState": STATE,
        "changeType": "created",
        "resource": f"Users/user-guid/Messages/{message_id}",
        "resourceData": {"@odata.type": "#Microsoft.Graph.Message", "id": message_id},
        "tenantId": "tenant-test",
    }
    entry.update(extra)
    return entry


def test_validation_token_is_echoed_without_the_api_key(client):
    response = client.post("/graph-notifications", params={"validationToken": "Validation: token 1/2"})
    assert response.status_code == 200
    assert response.text == "Validation: token 1/2"
    assert response.headers["content-type"].startswith("text/plain")
    assert response.headers["x-content-type-options"] == "nosniff"


def test_validation_refused_when_no_client_state_is_configured(client, monkeypatch):
    monkeypatch.delenv("GRAPH_NOTIFICATION_CLIENT_STATE", raising=False)
    response = client.post("/graph-notifications", params={"validationToken": "abc"})
    assert response.status_code == 503
    assert "abc" not in response.text


def test_oversized_validation_token_is_refused(client):
    assert client.post("/graph-notifications", params={"validationToken": "x" * 3000}).status_code == 400


def test_valid_notification_is_accepted_and_processed_in_the_background(client, processed):
    response = client.post("/graph-notifications", json={"value": [_entry("graph-msg-0001")]})
    assert response.status_code == 202
    assert response.json() == {"accepted": 1}
    assert processed == ["graph-msg-0001"]


def test_repeated_ids_in_one_delivery_are_processed_once(client, processed):
    payload = {"value": [_entry("graph-msg-0001"), _entry("graph-msg-0001"), _entry("graph-msg-0002")]}
    assert client.post("/graph-notifications", json=payload).status_code == 202
    assert processed == ["graph-msg-0001", "graph-msg-0002"]


def test_id_is_taken_from_the_resource_path_when_resource_data_is_absent(client, processed):
    entry = _entry("graph-msg-0003")
    del entry["resourceData"]
    assert client.post("/graph-notifications", json={"value": [entry]}).status_code == 202
    assert processed == ["graph-msg-0003"]


def test_wrong_client_state_is_rejected_and_nothing_runs(client, processed):
    response = client.post("/graph-notifications", json={"value": [_entry(clientState="forged")]})
    assert response.status_code == 401
    assert STATE not in response.text
    assert processed == []


def test_one_forged_entry_rejects_the_whole_delivery(client, processed):
    payload = {"value": [_entry("graph-msg-0001"), _entry("graph-msg-0002", clientState="forged")]}
    assert client.post("/graph-notifications", json=payload).status_code == 401
    assert processed == []


def test_missing_client_state_is_rejected(client, processed):
    entry = _entry()
    del entry["clientState"]
    assert client.post("/graph-notifications", json={"value": [entry]}).status_code == 401
    assert processed == []


def test_unset_server_secret_never_accepts_an_empty_client_state(client, processed, monkeypatch):
    monkeypatch.delenv("GRAPH_NOTIFICATION_CLIENT_STATE", raising=False)
    entry = _entry()
    entry["clientState"] = ""
    response = client.post("/graph-notifications", json={"value": [entry]})
    assert response.status_code == 503
    assert processed == []


@pytest.mark.parametrize("body", [b"not json", b"[]", b'{"value": []}', b'{"value": ["x"]}', b'{"other": 1}'])
def test_malformed_bodies_are_bad_requests(client, processed, body):
    response = client.post("/graph-notifications", content=body, headers={"Content-Type": "application/json"})
    assert response.status_code == 400
    assert processed == []


def test_oversized_body_is_refused(client, processed):
    padding = "x" * (300 * 1024)
    response = client.post("/graph-notifications", json={"value": [_entry(padding=padding)]})
    assert response.status_code == 413
    assert processed == []


def test_only_created_messages_are_processed(client, processed):
    payload = {"value": [_entry("graph-msg-0001", changeType="updated"), _entry("graph-msg-0002", changeType="deleted")]}
    response = client.post("/graph-notifications", json=payload)
    assert response.status_code == 202
    assert response.json() == {"accepted": 0}
    assert processed == []


def test_a_failing_message_does_not_block_the_next_one(client, monkeypatch):
    seen: list[str] = []

    def fake(*, mailbox_message_id, **_kwargs):
        seen.append(mailbox_message_id)
        if mailbox_message_id == "graph-msg-0001":
            raise RuntimeError("boom")
        return {"status": "internal_email_sent"}

    monkeypatch.setattr("mvp.api.process_mailbox_message", fake)
    payload = {"value": [_entry("graph-msg-0001"), _entry("graph-msg-0002")]}
    assert client.post("/graph-notifications", json=payload).status_code == 202
    assert seen == ["graph-msg-0001", "graph-msg-0002"]


def test_lifecycle_reauthorization_renews_the_subscription(client, processed, monkeypatch):
    renewed: list[bool] = []
    monkeypatch.setattr("mvp.api.ensure_subscription", lambda **_k: renewed.append(True) or {"status": "renewed"})
    entry = {"subscriptionId": "sub-test", "clientState": STATE, "lifecycleEvent": "reauthorizationRequired"}
    assert client.post("/graph-notifications", json={"value": [entry]}).status_code == 202
    assert renewed == [True]
    assert processed == []


def test_lifecycle_missed_runs_the_unread_sweep(client, processed, monkeypatch):
    swept: list[bool] = []
    monkeypatch.setattr("mvp.api._sweep_unread", lambda: swept.append(True))
    entry = {"subscriptionId": "sub-test", "clientState": STATE, "lifecycleEvent": "missed"}
    assert client.post("/graph-notifications", json={"value": [entry]}).status_code == 202
    assert swept == [True]


def test_lifecycle_entries_with_a_bad_client_state_do_nothing(client, monkeypatch):
    monkeypatch.setattr("mvp.api.ensure_subscription", lambda **_k: pytest.fail("must not renew"))
    entry = {"subscriptionId": "sub-test", "clientState": "forged", "lifecycleEvent": "subscriptionRemoved"}
    assert client.post("/graph-notifications", json={"value": [entry]}).status_code == 401


def test_every_other_route_still_needs_the_key(client):
    assert client.post("/process-mailbox-message", json={"mailbox_message_id": "x"}).status_code == 401
    assert client.post("/graph-subscription/renew").status_code == 401
    assert client.post("/graph-notifications/", json={"value": [_entry()]}).status_code == 401


def test_notifications_route_does_not_accept_get(client):
    assert client.get("/graph-notifications", params={"validationToken": "abc"}).status_code == 405


def test_parse_rejects_non_notification_shapes():
    for payload in (None, [], {}, {"value": "x"}, {"value": []}):
        with pytest.raises(ValueError):
            parse_notifications(payload)


class FakeGraph:
    def __init__(self, existing: list[dict] | None = None, *, fail: dict[str, int] | None = None):
        self.existing = list(existing or [])
        self.fail = fail or {}
        self.calls: list[tuple[str, str, dict | None]] = []

    def _maybe_fail(self, op: str) -> dict | None:
        if op in self.fail:
            return {"error": True, "status_code": self.fail[op]}
        return None

    def get(self, path, params=None):
        self.calls.append(("GET", path, None))
        return self._maybe_fail("get") or {"value": list(self.existing)}

    def post(self, path, json_body=None):
        self.calls.append(("POST", path, json_body))
        return self._maybe_fail("post") or {"id": "sub-new", **(json_body or {})}

    def patch(self, path, json_body):
        self.calls.append(("PATCH", path, json_body))
        return self._maybe_fail("patch") or {}

    def delete(self, path):
        self.calls.append(("DELETE", path, None))
        return self._maybe_fail("delete") or {}


def _sub(sub_id: str = "sub-1", *, url: str = URL, resource: str | None = None) -> dict:
    return {
        "id": sub_id,
        "resource": resource or f"users/{MAILBOX}/mailFolders/Inbox/messages",
        "notificationUrl": url,
    }


def test_ensure_creates_a_subscription_when_none_exists():
    graph = FakeGraph()
    result = ensure_subscription(graph, now=NOW)
    assert result == {"status": "created", "expires_at": "2026-11-05T05:00:00.0000000Z"}
    verb, path, body = graph.calls[-1]
    assert (verb, path) == ("POST", "/subscriptions")
    assert body["changeType"] == "created"
    assert body["notificationUrl"] == URL
    assert body["lifecycleNotificationUrl"] == URL
    assert body["clientState"] == STATE
    assert body["resource"] == f"users/{MAILBOX}/mailFolders/Inbox/messages"
    assert SUBSCRIPTION_MINUTES <= 4230
    assert STATE not in repr(result)


def test_ensure_renews_the_existing_subscription_instead_of_duplicating_it():
    graph = FakeGraph([_sub("sub-1")])
    result = ensure_subscription(graph, now=NOW)
    assert result["status"] == "renewed"
    assert [call[0] for call in graph.calls] == ["GET", "PATCH"]
    assert graph.calls[-1][1] == "/subscriptions/sub-1"


def test_ensure_ignores_subscriptions_for_other_resources_or_urls():
    graph = FakeGraph(
        [
            _sub("other-url", url="https://elsewhere.example.test/hook"),
            _sub("other-mailbox", resource="users/someone@example.test/mailFolders/Inbox/messages"),
        ]
    )
    assert ensure_subscription(graph, now=NOW)["status"] == "created"
    assert not any(call[0] == "PATCH" for call in graph.calls)


def test_ensure_removes_duplicate_subscriptions_after_renewing():
    graph = FakeGraph([_sub("sub-1"), _sub("sub-2")])
    assert ensure_subscription(graph, now=NOW)["status"] == "renewed"
    assert ("DELETE", "/subscriptions/sub-2", None) in graph.calls


def test_ensure_recreate_deletes_first_and_creates_with_the_current_secret():
    graph = FakeGraph([_sub("sub-1")])
    result = ensure_subscription(graph, recreate=True, now=NOW)
    assert result["status"] == "created"
    assert [call[0] for call in graph.calls] == ["GET", "DELETE", "POST"]


def test_ensure_recreates_when_the_stored_subscription_has_vanished():
    graph = FakeGraph([_sub("sub-1")], fail={"patch": 404})
    assert ensure_subscription(graph, now=NOW)["status"] == "created"


@pytest.mark.parametrize(
    ("fail", "category"),
    [
        ({"get": 500}, "subscription_list_failed"),
        ({"post": 400}, "subscription_create_failed"),
    ],
)
def test_ensure_reports_graph_failures_by_category_only(fail, category):
    with pytest.raises(SubscriptionError) as caught:
        ensure_subscription(FakeGraph(fail=fail), now=NOW)
    assert caught.value.category == category


def test_ensure_reports_renew_failure():
    with pytest.raises(SubscriptionError) as caught:
        ensure_subscription(FakeGraph([_sub()], fail={"patch": 500}), now=NOW)
    assert caught.value.category == "subscription_renew_failed"


def test_ensure_requires_https_and_a_client_state(monkeypatch):
    monkeypatch.setenv("GRAPH_NOTIFICATION_URL", "http://salesflow.example.test/graph-notifications")
    with pytest.raises(NotificationsNotConfigured) as caught:
        ensure_subscription(FakeGraph(), now=NOW)
    assert caught.value.category == "notification_url_not_https"
    monkeypatch.setenv("GRAPH_NOTIFICATION_URL", URL)
    monkeypatch.setenv("GRAPH_NOTIFICATION_CLIENT_STATE", "")
    with pytest.raises(NotificationsNotConfigured) as caught:
        ensure_subscription(FakeGraph(), now=NOW)
    assert caught.value.category == "client_state_not_configured"


def test_ensure_refuses_a_client_state_longer_than_graph_allows(monkeypatch):
    monkeypatch.setenv("GRAPH_NOTIFICATION_CLIENT_STATE", "x" * 129)
    with pytest.raises(NotificationsNotConfigured) as caught:
        ensure_subscription(FakeGraph(), now=NOW)
    assert caught.value.category == "client_state_too_long"


def test_renew_route_returns_status_and_expiry_only(client, monkeypatch):
    monkeypatch.setattr(
        "mvp.api.ensure_subscription",
        lambda **kwargs: {"status": "renewed", "expires_at": "2026-11-05T05:00:00.0000000Z", "recreate": kwargs["recreate"]},
    )
    response = client.post("/graph-subscription/renew", headers={"X-SalesFlow-Key": KEY})
    assert response.status_code == 200
    assert response.json()["recreate"] is False
    again = client.post("/graph-subscription/renew", headers={"X-SalesFlow-Key": KEY}, json={"recreate": True})
    assert again.json()["recreate"] is True


def test_renew_route_signals_failure_with_a_non_2xx_status(client, monkeypatch):
    def not_configured(**_kwargs):
        raise NotificationsNotConfigured("notification_url_not_https")

    monkeypatch.setattr("mvp.api.ensure_subscription", not_configured)
    response = client.post("/graph-subscription/renew", headers={"X-SalesFlow-Key": KEY})
    assert response.status_code == 503
    assert response.json() == {"status": "technical_failure", "error_category": "notification_url_not_https"}

    def graph_down(**_kwargs):
        raise SubscriptionError("subscription_create_failed")

    monkeypatch.setattr("mvp.api.ensure_subscription", graph_down)
    response = client.post("/graph-subscription/renew", headers={"X-SalesFlow-Key": KEY})
    assert response.status_code == 502
    assert STATE not in response.text
    assert SECRET not in response.text


def test_env_examples_leave_the_graph_notification_values_blank():
    for name in (".env.example", ".env.local.example"):
        values = {}
        for line in (ROOT / name).read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.startswith("#"):
                key, value = line.split("=", 1)
                values[key] = value.strip()
        assert values["GRAPH_NOTIFICATION_URL"] == ""
        assert values["GRAPH_NOTIFICATION_CLIENT_STATE"] == ""

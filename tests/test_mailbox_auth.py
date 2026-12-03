"""Authorisation, send-guard, Graph adapter (mocked), mailbox runner."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from poc.authz import CachedAuthorisation, EntraGroupAuthorisation, StaticListAuthorisation
from poc.email_ports import AuthzDecision
from poc.graph_mail import GraphMailAdapter
from poc.intake import IncomingMessage, ProcessedStore, validate_intake
from poc.internal_email import compose_internal_email
from poc.mailbox_service import run_once
from poc.send_guard import validate_outgoing
from poc.settings import QuoteGroundSettings, SettingsError, load_quoteground_settings

SALES = "sales.rep@example.test"
CUSTOMER = "buyer@customer.test"
GROUP = "11111111-1111-1111-1111-111111111111"


@pytest.fixture(autouse=True)
def _synthetic_mailbox_env(monkeypatch):
    monkeypatch.setenv("QUOTEGROUND_AUTH_MODE", "static")
    monkeypatch.setenv("QUOTEGROUND_APPROVED_SENDERS", SALES)
    monkeypatch.setenv("QUOTEGROUND_INTERNAL_DOMAINS", "example.test")
    monkeypatch.delenv("QUOTEGROUND_MAILBOX_POLL", raising=False)


def _settings(**kwargs) -> QuoteGroundSettings:
    base = load_quoteground_settings()
    data = {**base.__dict__, **kwargs}
    return QuoteGroundSettings(**data)


def test_static_unauthorised():
    auth = StaticListAuthorisation(frozenset({SALES}))
    assert auth.decide("intern@example.test").authorised is False


def test_entra_missing_group_unavailable():
    settings = _settings(authorised_group_id="", auth_mode="entra_group")
    entra = EntraGroupAuthorisation(settings, graph_post=lambda *a, **k: {}, graph_get=lambda *a, **k: {})
    decision = entra.decide(SALES)
    assert decision.unavailable is True
    assert decision.authorised is False


def test_entra_removed_member():
    settings = _settings(authorised_group_id=GROUP, auth_mode="entra_group")

    def get(path, params=None):
        return {"id": "user-1", "accountEnabled": True}

    def post(path, json_body=None):
        return {"value": []}

    entra = EntraGroupAuthorisation(settings, graph_post=post, graph_get=get)
    assert entra.decide(SALES).authorised is False
    assert entra.decide(SALES).reason == "not_in_authorised_group"


def test_entra_guest_rejected():
    settings = _settings(authorised_group_id=GROUP, auth_mode="entra_group")

    def get(path, params=None):
        return {
            "id": "user-g",
            "userPrincipalName": "buyer_gmail.com#EXT#@contoso.onmicrosoft.com",
            "mail": "buyer@gmail.com",
        }

    def post(path, json_body=None):
        raise AssertionError("must not call checkMemberGroups for guests")

    entra = EntraGroupAuthorisation(settings, graph_post=post, graph_get=get)
    decision = entra.decide("buyer_gmail.com#EXT#@contoso.onmicrosoft.com")
    assert decision.authorised is False
    assert decision.reason == "guest_or_external_account"


def test_intake_skips_domain_allowlist_when_empty(monkeypatch):
    monkeypatch.setenv("QUOTEGROUND_INTERNAL_DOMAINS", "")
    monkeypatch.setenv("QUOTEGROUND_AUTH_MODE", "static")
    monkeypatch.setenv("QUOTEGROUND_APPROVED_SENDERS", SALES)
    msg = IncomingMessage(
        authenticated_sender=SALES,
        subject="Fwd: RFQ",
        body="Please quote 1896-S",
        mailbox_message_id="dom-1",
    )
    gate = validate_intake(msg, authorizer=StaticListAuthorisation(frozenset({SALES})))
    assert gate["ok"] is True


def test_entra_member_ok():
    settings = _settings(authorised_group_id=GROUP, auth_mode="entra_group")

    def get(path, params=None):
        return {"id": "user-1", "accountEnabled": True}

    def post(path, json_body=None):
        return {"value": [GROUP]}

    entra = EntraGroupAuthorisation(settings, graph_post=post, graph_get=get)
    assert entra.decide(SALES).authorised is True


def test_entra_provider_unavailable():
    settings = _settings(authorised_group_id=GROUP, auth_mode="entra_group")
    entra = EntraGroupAuthorisation(settings, graph_post=None, graph_get=None)
    decision = entra.decide(SALES)
    assert decision.unavailable is True


def test_cache_expires(monkeypatch):
    calls = {"n": 0}

    class Inner:
        def decide(self, sender):
            calls["n"] += 1
            return AuthzDecision(True, "ok")

    cached = CachedAuthorisation(Inner(), ttl_seconds=60)
    times = [0.0, 10.0, 70.0]

    def fake_mono():
        return times.pop(0)

    monkeypatch.setattr("poc.authz.time.monotonic", fake_mono)
    cached.decide(SALES)
    cached.decide(SALES)
    cached.decide(SALES)
    assert calls["n"] == 2


def test_send_guard_rejects_customer_and_cc():
    auth = StaticListAuthorisation(frozenset({SALES}))
    bad = {"to": [SALES], "cc": [CUSTOMER], "bcc": [], "send_to_customer": False}
    ok, reason = validate_outgoing(
        envelope=bad, authenticated_sender=SALES, original_customer=CUSTOMER, authorizer=auth
    )
    assert ok is False
    assert reason == "cc_or_bcc_not_empty"
    mail = compose_internal_email(
        status="not_rfq",
        sales_rep=SALES,
        original_subject="x",
        original_request="",
        original_customer=CUSTOMER,
    )
    ok2, _ = validate_outgoing(
        envelope=mail, authenticated_sender=SALES, original_customer=CUSTOMER, authorizer=auth
    )
    assert ok2 is True
    assert mail["cc"] == []
    assert mail["bcc"] == []
    assert CUSTOMER not in mail["to"]


def test_loop_when_sender_is_mailbox(monkeypatch):
    monkeypatch.setenv("QUOTEGROUND_MAILBOX_ADDRESS", "quoteground@example.test")
    monkeypatch.setenv("QUOTEGROUND_AUTH_MODE", "static")
    msg = IncomingMessage(
        authenticated_sender="quoteground@example.test",
        subject="hello",
        body="Please quote 1896-S",
        mailbox_message_id="x",
    )
    gate = validate_intake(msg, authorizer=StaticListAuthorisation(frozenset({SALES})))
    assert gate["ok"] is False
    assert gate["reason"] == "quoteground_loop"


def test_poll_requires_mailbox(monkeypatch):
    monkeypatch.setenv("QUOTEGROUND_MAILBOX_POLL", "true")
    monkeypatch.setenv("QUOTEGROUND_MAILBOX_ADDRESS", "")
    monkeypatch.setenv("QUOTEGROUND_AUTH_MODE", "entra_group")
    with pytest.raises(SettingsError):
        load_quoteground_settings().require_mailbox_for_poll()


def test_run_once_authorised_synthetic():
    class Recv:
        def list_new_messages(self):
            return [
                {
                    "authenticated_sender": SALES,
                    "subject": "Fwd",
                    "body": "Thanks for lunch yesterday.",
                    "mailbox_message_id": "g1",
                    "internet_message_id": "<id@test>",
                    "headers": {},
                    "attachments": [],
                    "mailbox": "",
                }
            ]

        def mark_processed(self, _mid):
            self.marked = True

    class Send:
        def __init__(self):
            self.sent = None

        def send_internal(self, **kwargs):
            self.sent = kwargs
            assert kwargs["to"] == SALES
            assert not kwargs.get("cc")

    recv, send = Recv(), Send()
    store = ProcessedStore(memory=set())
    results = run_once(
        receiver=recv,
        sender=send,
        authorizer=StaticListAuthorisation(frozenset({SALES})),
        store=store,
        bc_lookup=lambda n: ([], "live_bc"),
        drafter=lambda *_: {},
    )
    assert results[0]["status"] in {"not_rfq", "internal_email_sent"}
    assert send.sent["to"] == SALES


class _Client:
    def __init__(self, status: int):
        self.status = status

    def get(self, path, params=None):
        return {"error": True, "status_code": self.status}

    def post(self, path, json_body=None):
        return {"error": True, "status_code": self.status}

    def patch(self, path, json_body=None):
        return {"error": True, "status_code": self.status}


def test_negative_probe_status_only():
    adapter = GraphMailAdapter.__new__(GraphMailAdapter)
    adapter.settings = _settings(mailbox_address="qg@example.test")
    adapter.client = _Client(403)
    assert adapter.probe_unrelated_mailbox("other@example.test") == 403
    assert adapter.probe_send_as_unrelated("other@example.test") == 403

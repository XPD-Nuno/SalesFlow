"""Mailbox poll behaviour. Synthetic Graph adapters only. n8n repeats the one-shot poll."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from poc.authz import StaticListAuthorisation
from poc.bc_client import BusinessCentralApiError
from poc.intake import ProcessedStore
from poc.mailbox_service import run_once

SALES = "sales.rep@example.test"
CUSTOMER = "buyer@customer.test"
MAILBOX = "quoteground@example.test"


@pytest.fixture(autouse=True)
def _poll_env(monkeypatch):
    monkeypatch.setenv("QUOTEGROUND_AUTH_MODE", "static")
    monkeypatch.setenv("QUOTEGROUND_APPROVED_SENDERS", SALES)
    monkeypatch.setenv("QUOTEGROUND_INTERNAL_DOMAINS", "example.test")
    monkeypatch.setenv("QUOTEGROUND_MAILBOX_ADDRESS", MAILBOX)
    monkeypatch.setenv("QUOTEGROUND_MAILBOX_POLL", "true")
    monkeypatch.delenv("QUOTEGROUND_MAILBOX_POLL", raising=False)
    monkeypatch.setenv("QUOTEGROUND_MAILBOX_POLL", "true")
    yield


def _row(sku: str = "1896-S") -> dict:
    return {
        "item_id": sku,
        "sku": sku,
        "description": f"Item {sku}",
        "unit_price": 1000.8,
        "list_price": 1000.8,
        "currency_code": "USD",
        "stock_qty": 510,
        "source_system": "business_central:cronus",
        "source_id": f"id-{sku}",
        "lead_time_days": None,
        "picture": {"status": "unavailable"},
    }


class FakeRecv:
    def __init__(self, batches: list[list[dict]]):
        self.batches = list(batches)
        self.marked: list[str] = []

    def list_new_messages(self):
        if not self.batches:
            return []
        return self.batches.pop(0)

    def mark_processed(self, message_id: str) -> None:
        self.marked.append(message_id)


class FakeSend:
    def __init__(self):
        self.sent: list[dict] = []

    def send_internal(self, *, to, subject, body, headers, attachments=None):
        self.sent.append(
            {
                "to": to,
                "subject": subject,
                "body": body,
                "headers": headers or {},
                "attachments": attachments or [],
            }
        )
        return "graph-message-id"


def test_two_polls_process_new_rfq_once_without_customer_or_loop(monkeypatch):
    message = {
        "authenticated_sender": SALES,
        "subject": "Fwd: LIVE ATTACHMENT TEST 5 - PDF RFQ",
        "body": (
            "Please quote the attached list.\n\n"
            "From: Alex Buyer <buyer@customer.test>\n"
            "Sent: 3 Oct 2026\n"
            "Subject: desks\n\n"
            "See attachment.\n"
        ),
        "mailbox_message_id": "auto-msg-1",
        "internet_message_id": "<auto-1@test>",
        "headers": {},
        "attachments": [
            {
                "filename": "sample_rfq.pdf",
                "text": "Please quote 2 ATHENS desks (1896-S) and 2 pedestals (1906-S).\n",
                "size": 40,
            }
        ],
    }
    # First cycle sees the unread RFQ; later cycles see nothing (already marked read).
    # Cycle 1: new RFQ. Cycle 2: same id again (duplicate). No per-message manual launch.
    recv = FakeRecv([[message], [message]])
    send = FakeSend()
    store = ProcessedStore(memory=set())

    def bc(numbers):
        return [_row(n) for n in numbers if n in {"1896-S", "1906-S"}], "live_bc"

    cycles = [
        run_once(
            receiver=recv,
            sender=send,
            authorizer=StaticListAuthorisation(frozenset({SALES})),
            store=store,
            bc_lookup=bc,
        )
        for _ in range(2)
    ]
    assert len(send.sent) == 1
    assert send.sent[0]["to"] == SALES
    assert CUSTOMER not in send.sent[0]["to"]
    assert send.sent[0]["headers"].get("X-QuoteGround-Internal") == "true"
    assert "auto-msg-1" in recv.marked
    statuses = [item.get("status") for batch in cycles for item in batch]
    assert statuses.count("internal_email_sent") == 1
    assert "duplicate_skipped" in statuses
    assert all((item.get("send_to_customer") is False) or ("send_to_customer" not in item) for batch in cycles for item in batch)


def test_poller_does_not_loop_on_own_mailbox_sender():
    recv = FakeRecv(
        [
            [
                {
                    "authenticated_sender": MAILBOX,
                    "subject": "QuoteGround review: desks",
                    "body": "INTERNAL WARNING",
                    "mailbox_message_id": "loop-1",
                    "headers": {"X-QuoteGround-Internal": "true"},
                    "attachments": [],
                }
            ]
        ]
    )
    send = FakeSend()
    results = run_once(
        receiver=recv,
        sender=send,
        authorizer=StaticListAuthorisation(frozenset({SALES, MAILBOX})),
        store=ProcessedStore(memory=set()),
        bc_lookup=lambda _n: (_ for _ in ()).throw(BusinessCentralApiError("should_not_query")),
    )
    assert results[0]["status"] == "duplicate_skipped"
    assert results[0].get("query_bc") is False
    assert send.sent == []
    assert "loop-1" in recv.marked

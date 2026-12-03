"""Event-driven entry: process exactly one mailbox message by its Graph id.

The caller (n8n or a Graph change notification) only names the message. Python fetches it,
runs the same pipeline and the same internal send as the poll, and reuses the persistent
dedupe store, so a message that is processed twice still produces one proposal.
"""

from __future__ import annotations

import logging
import os
import threading
from contextlib import contextmanager
from typing import Any, Callable, Iterator

from poc.authz import build_authorisation_provider
from poc.graph_mail import GraphApiError, GraphClient, GraphMailAdapter, GraphReceiver, GraphSender
from poc.intake import ProcessedStore, open_processed_store
from poc.mailbox_service import deliver_outcome, incoming_from_row, send_retry_limit
from poc.pipeline import process_message
from poc.settings import SettingsError, load_quoteground_settings

_LOG = logging.getLogger("quoteground.mailbox")

# One pipeline run at a time per API process, whether it was started by the poll or by a message
# event. Check-then-remember on the dedupe store is only safe while this lock is held.
_PIPELINE_LOCK = threading.Lock()

DEFAULT_LOCK_WAIT_SECONDS = 120.0


class PipelineBusy(RuntimeError):
    pass


@contextmanager
def pipeline_lock(timeout: float = DEFAULT_LOCK_WAIT_SECONDS) -> Iterator[None]:
    if not _PIPELINE_LOCK.acquire(timeout=max(0.0, timeout)):
        raise PipelineBusy("another mailbox run holds the pipeline")
    try:
        yield
    finally:
        _PIPELINE_LOCK.release()


def event_lock_wait_seconds() -> float:
    raw = (os.getenv("QUOTEGROUND_EVENT_LOCK_WAIT_SECONDS") or "").strip()
    try:
        return max(0.0, min(float(raw), 600.0)) if raw else DEFAULT_LOCK_WAIT_SECONDS
    except ValueError:
        return DEFAULT_LOCK_WAIT_SECONDS


def public_row(outcome: dict) -> dict:
    """Status and error category only. No mailbox bodies, recipients or drafts."""
    audit = outcome.get("audit") or {}
    status = outcome.get("status")
    if status == "internal_email_sent" and audit.get("final_status") == "technical_failure":
        status = "technical_failure"
    return {"status": status, "error_category": audit.get("error_category")}


def _response(
    mailbox_message_id: str,
    status: str,
    *,
    error_category: str | None = None,
    internal_email_sent: bool = False,
    retryable: bool = False,
) -> dict[str, Any]:
    return {
        "status": status,
        "mailbox_message_id": mailbox_message_id,
        "already_processed": status == "duplicate_skipped" and error_category == "duplicate",
        "internal_email_sent": internal_email_sent,
        "retryable": retryable,
        "error_category": error_category,
        "send_to_customer": False,
        "human_must_review_before_send": True,
    }


def _graph_error_is_transient(exc: GraphApiError) -> bool:
    code = exc.status_code
    return code is None or code == 429 or code >= 500


def process_mailbox_message(
    *,
    mailbox_message_id: str,
    mailbox: str = "",
    receiver=None,
    sender=None,
    authorizer=None,
    store: ProcessedStore | None = None,
    bc_lookup: Callable | None = None,
    drafter: Callable | None = None,
) -> dict[str, Any]:
    """Fetch one Graph message and run it through the pipeline. Safe to call repeatedly."""
    mid = (mailbox_message_id or "").strip()
    if not mid:
        return _response("", "invalid_request", error_category="mailbox_message_id_required")

    settings = load_quoteground_settings()
    expected_mailbox = (settings.mailbox_address or "").strip().lower()
    requested_mailbox = (mailbox or "").strip().lower()
    if requested_mailbox and expected_mailbox and requested_mailbox != expected_mailbox:
        return _response(mid, "sender_rejected", error_category="wrong_mailbox")

    adapter = None
    if receiver is None or sender is None:
        try:
            settings.require_configured_mailbox()
        except SettingsError:
            return _response(mid, "technical_failure", error_category="mailbox_not_configured")
        adapter = GraphMailAdapter()
    recv = receiver or GraphReceiver(adapter)
    send = sender or GraphSender(adapter)
    auth = authorizer
    if auth is None:
        client = GraphClient(settings)
        auth = build_authorisation_provider(settings, graph_post=client.post, graph_get=client.get)

    try:
        with pipeline_lock(timeout=event_lock_wait_seconds()):
            return _process_locked(
                mid,
                settings.mailbox_address,
                recv,
                send,
                auth,
                store if store is not None else open_processed_store(),
                bc_lookup,
                drafter,
            )
    except PipelineBusy:
        return _response(mid, "processing_in_progress", error_category="busy", retryable=True)


def _process_locked(mid, default_mailbox, recv, send, auth, store, bc_lookup, drafter) -> dict[str, Any]:
    try:
        raw = recv.get_message(mid)
    except GraphApiError as exc:
        if exc.status_code == 404:
            return _response(mid, "message_not_found", error_category="message_not_found")
        _LOG.warning("event fetch failed http=%s", exc.status_code)
        return _response(
            mid,
            "technical_failure",
            error_category="graph_fetch_failed",
            retryable=_graph_error_is_transient(exc),
        )
    except Exception:
        _LOG.exception("event fetch failed")
        return _response(mid, "technical_failure", error_category="graph_fetch_failed", retryable=True)

    message = incoming_from_row(raw, default_mailbox)
    if not message.mailbox_message_id:
        message.mailbox_message_id = mid

    try:
        outcome = process_message(
            message,
            store=store,
            authorizer=auth,
            bc_lookup=bc_lookup,
            drafter=drafter,
        )
    except Exception:
        _LOG.exception("event pipeline failed")
        # The pipeline stores the id before it finishes. Release it so a retry can run, but only
        # while the bounded retry budget lasts; afterwards the id stays and the message is terminal.
        attempts = store.record_attempt(message.duplicate_key)
        if attempts < send_retry_limit():
            store.forget(message.duplicate_key)
            return _response(mid, "technical_failure", error_category="processing_failed", retryable=True)
        store.remember(message.duplicate_key)
        return _response(mid, "technical_failure", error_category="processing_retries_exhausted")

    deliver_outcome(
        outcome,
        message,
        store=store,
        sender=send,
        receiver=recv,
        authorizer=auth,
    )
    row = public_row(outcome)
    status = row["status"] or "technical_failure"
    sent = bool((outcome.get("audit") or {}).get("internal_email_sent"))
    retryable = status == "internal_email_failed" and row["error_category"] == "graph_send_failed"
    _LOG.info("event processed status=%s sent=%s", status, sent)
    return _response(
        mid,
        status,
        error_category=row["error_category"],
        internal_email_sent=sent,
        retryable=retryable,
    )

"""One mailbox poll: run the core pipeline and send one internal result. n8n schedules repeats."""

from __future__ import annotations

import logging
import os
from pathlib import Path

from poc.authz import build_authorisation_provider
from poc.graph_mail import GraphClient, GraphMailAdapter, GraphReceiver, GraphSender
from poc.intake import IncomingMessage, ProcessedStore, open_processed_store
from poc.pipeline import process_message
from poc.send_guard import validate_outgoing
from poc.settings import load_quoteground_settings

ROOT = Path(__file__).resolve().parents[1]

_LOG = logging.getLogger("quoteground.mailbox")


def mailbox_log_path() -> Path:
    """Status log. Override with QUOTEGROUND_MAILBOX_LOG so tests never write data/*.log."""
    raw = (os.getenv("QUOTEGROUND_MAILBOX_LOG") or "").strip()
    if not raw:
        return ROOT / "data" / "mailbox_poll.log"
    path = Path(raw)
    if not path.is_absolute():
        path = ROOT / path
    return path


def reset_mailbox_logging() -> None:
    """Drop handlers so the next configure follows the current log path."""
    for handler in list(_LOG.handlers):
        _LOG.removeHandler(handler)
        try:
            handler.close()
        except OSError:
            pass


def _configure_logging() -> None:
    if _LOG.handlers:
        return
    _LOG.setLevel(logging.INFO)
    formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    stream = logging.StreamHandler()
    stream.setFormatter(formatter)
    _LOG.addHandler(stream)
    path = mailbox_log_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    file_handler = logging.FileHandler(path, encoding="utf-8")
    file_handler.setFormatter(formatter)
    _LOG.addHandler(file_handler)


def send_retry_limit() -> int:
    raw = (os.getenv("QUOTEGROUND_SEND_RETRY_LIMIT") or "3").strip()
    try:
        value = int(raw)
    except ValueError:
        value = 3
    return max(1, min(value, 20))


def deliver_outcome(
    outcome: dict,
    message: IncomingMessage,
    *,
    store: ProcessedStore,
    sender,
    receiver,
    authorizer,
) -> None:
    """Send the internal review mail for one pipeline outcome and mark the message read.

    Shared by the poll and the event-driven path so send, retry and mark-read rules stay identical.
    The message stays unread only while a Graph send failure can still be retried.
    """
    mail = outcome.get("internal_email")
    mark_read = True
    if mail and outcome.get("status") not in {"sender_rejected", "duplicate_skipped"}:
        ok, reason = validate_outgoing(
            envelope=mail,
            authenticated_sender=message.sender_norm,
            original_customer=message.original_customer_sender,
            authorizer=authorizer,
        )
        if not ok:
            outcome["status"] = "internal_email_failed"
            outcome["state"] = "internal_email_failed"
            outcome["audit"]["internal_email_sent"] = False
            outcome["audit"]["error_category"] = reason
        else:
            try:
                sender.send_internal(
                    to=mail["to"][0],
                    subject=mail["subject"],
                    body=mail.get("body_html") or mail["body"],
                    headers=mail.get("headers") or {"X-QuoteGround-Internal": "true"},
                    attachments=mail.get("attachments") or [],
                )
                store.mark_sent(message.duplicate_key)
                outcome["status"] = "internal_email_sent"
                outcome["state"] = "internal_email_sent"
                outcome["audit"]["internal_email_sent"] = True
            except Exception:
                attempts = store.record_attempt(message.duplicate_key)
                outcome["status"] = "internal_email_failed"
                outcome["state"] = "internal_email_failed"
                outcome["audit"]["internal_email_sent"] = False
                if attempts < send_retry_limit():
                    store.forget(message.duplicate_key)
                    outcome["audit"]["error_category"] = "graph_send_failed"
                else:
                    outcome["audit"]["error_category"] = "send_retries_exhausted"
                mark_read = False
    if mark_read and message.mailbox_message_id:
        try:
            receiver.mark_processed(message.mailbox_message_id)
        except Exception:
            pass


def incoming_from_row(raw: dict, default_mailbox: str) -> IncomingMessage:
    return IncomingMessage(
        authenticated_sender=raw.get("authenticated_sender") or "",
        subject=raw.get("subject") or "",
        body=raw.get("body") or "",
        mailbox_message_id=raw.get("mailbox_message_id") or "",
        internet_message_id=raw.get("internet_message_id") or "",
        conversation_id=raw.get("conversation_id") or "",
        received_at=raw.get("received_at") or "",
        mailbox=raw.get("mailbox") or default_mailbox,
        attachments=raw.get("attachments") or [],
        headers=raw.get("headers") or {},
    )


def run_once(
    *,
    receiver=None,
    sender=None,
    authorizer=None,
    store: ProcessedStore | None = None,
    bc_lookup=None,
    drafter=None,
) -> list[dict]:
    settings = load_quoteground_settings()
    if receiver is None:
        settings.require_mailbox_for_poll()
    adapter = GraphMailAdapter() if receiver is None or sender is None else None
    recv = receiver or GraphReceiver(adapter)
    send = sender or GraphSender(adapter)
    auth = authorizer
    if auth is None:
        client = GraphClient(settings)
        auth = build_authorisation_provider(settings, graph_post=client.post, graph_get=client.get)
    active_store = store if store is not None else open_processed_store()
    results = []
    for raw in recv.list_new_messages():
        message = incoming_from_row(raw, settings.mailbox_address)
        outcome = process_message(
            message,
            store=active_store,
            authorizer=auth,
            bc_lookup=bc_lookup,
            drafter=drafter,
        )
        deliver_outcome(
            outcome,
            message,
            store=active_store,
            sender=send,
            receiver=recv,
            authorizer=auth,
        )
        results.append(outcome)
    return results


def main(argv: list[str] | None = None) -> None:
    """One poll, then exit. n8n is the scheduler."""
    import argparse

    parser = argparse.ArgumentParser(
        description="QuoteGround mailbox poll, one cycle (internal review emails only). n8n schedules repeats."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Accepted for compatibility. The command always processes unread messages once and exits.",
    )
    parser.parse_args(argv)
    _configure_logging()
    results = run_once()
    print("processed", len(results))
    for item in results:
        print("status", item.get("status"))


if __name__ == "__main__":
    main()

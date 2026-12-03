"""HTTP wrapper for the live pipeline. No send-to-customer endpoint.

n8n calls POST /poll-once (scheduled sweep) or POST /process-mailbox-message (one message, as
soon as it arrives). On the VPS, Microsoft Graph calls POST /graph-notifications directly.
Python remains the only quoting engine.
"""

from __future__ import annotations

import json
import logging
import os
import secrets
import sys
import threading
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, Request
from fastapi.responses import JSONResponse, PlainTextResponse
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv

load_dotenv(ROOT / ".env")

from poc.graph_notifications import (
    NotificationsNotConfigured,
    SubscriptionError,
    client_state_ok,
    ensure_subscription,
    lifecycle_events,
    new_message_ids,
    notifications_configured,
    parse_notifications,
)
from poc.intake import IncomingMessage, open_processed_store
from poc.mailbox_process import PipelineBusy, pipeline_lock, process_mailbox_message, public_row
from poc.mailbox_service import run_once
from poc.pipeline import process_message, run_quote
from poc.send_guard import validate_outgoing
from poc.settings import SettingsError, load_quoteground_settings

app = FastAPI(title="QuoteGround MVP", version="2.3")
_POLL_LOCK = threading.Lock()
_API_KEY_HEADER = "x-salesflow-key"
_LOG = logging.getLogger("quoteground.mailbox")
# Routes that skip the shared key. Graph cannot send custom headers; /graph-notifications
# authenticates every request with the clientState secret instead.
_KEY_EXEMPT_PATHS = frozenset({"/health", "/graph-notifications"})
_MAX_NOTIFICATION_BYTES = 256 * 1024
_MAX_VALIDATION_TOKEN = 2048


class RfqIn(BaseModel):
    rfq_text: str


class MailboxMessageIn(BaseModel):
    mailbox_message_id: str = Field(min_length=1, max_length=2048)
    mailbox: str = Field(default="", max_length=320)


class SubscriptionIn(BaseModel):
    recreate: bool = False


class ForwardIn(BaseModel):
    authenticated_sender: str
    subject: str
    body: str
    mailbox_message_id: str
    mailbox: str = ""
    internet_message_id: str = ""
    attachments: list[dict] = Field(default_factory=list)
    original_customer_sender: str | None = None
    is_quoteground_generated: bool = False
    headers: dict[str, str] = Field(default_factory=dict)


def _api_key_ok(presented: str | None) -> bool:
    expected = (os.getenv("SALESFLOW_API_KEY") or "").strip()
    got = (presented or "").strip()
    if not expected or not got or len(got) != len(expected):
        return False
    return secrets.compare_digest(got, expected)


def public_poll_row(outcome: dict) -> dict:
    """Scheduler view: status and error category only. No mailbox bodies."""
    return public_row(outcome)


@app.middleware("http")
async def require_salesflow_api_key(request: Request, call_next):
    if request.url.path in _KEY_EXEMPT_PATHS:
        return await call_next(request)
    if not _api_key_ok(request.headers.get(_API_KEY_HEADER)):
        return JSONResponse({"detail": "unauthorized"}, status_code=401)
    return await call_next(request)


@app.post("/draft")
def draft(body: RfqIn):
    result = run_quote(body.rfq_text)
    result["human_must_review_before_send"] = True
    result["send_to_customer"] = False
    return result


@app.post("/process-forward")
def process_forward(body: ForwardIn):
    message = IncomingMessage(**body.model_dump())
    result = process_message(message, store=open_processed_store())
    mail = result.get("internal_email")
    if mail:
        ok, reason = validate_outgoing(
            envelope=mail,
            authenticated_sender=message.sender_norm,
            original_customer=message.original_customer_sender,
            authorizer=getattr(message, "_authorizer", None),
        )
        if not ok:
            result["status"] = "internal_email_failed"
            result["state"] = "internal_email_failed"
            result["internal_email"] = None
            result.setdefault("audit", {})
            result["audit"]["internal_email_sent"] = False
            result["audit"]["error_category"] = reason
    result["send_to_customer"] = False
    return result


def _run_poll() -> list[dict]:
    """One poll under both locks. The pipeline lock is shared with the by-message path."""
    if not _POLL_LOCK.acquire(blocking=False):
        return [{"status": "poll_in_progress", "error_category": "overlap"}]
    try:
        try:
            load_quoteground_settings().require_configured_mailbox()
        except SettingsError:
            return [{"status": "technical_failure", "error_category": "mailbox_not_configured"}]
        try:
            with pipeline_lock():
                return [public_poll_row(row) for row in run_once(store=open_processed_store())]
        except PipelineBusy:
            return [{"status": "poll_in_progress", "error_category": "overlap"}]
    finally:
        _POLL_LOCK.release()


@app.post("/poll-once")
def poll_once():
    return _run_poll()


@app.post("/process-mailbox-message")
def process_mailbox_message_endpoint(body: MailboxMessageIn):
    """Process one message by Graph id. Idempotent: the same id never yields two proposals."""
    return process_mailbox_message(mailbox_message_id=body.mailbox_message_id, mailbox=body.mailbox)


@app.post("/graph-subscription/renew")
def renew_graph_subscription(body: SubscriptionIn | None = None):
    """Create or extend the Inbox change-notification subscription. n8n calls this daily."""
    try:
        return ensure_subscription(recreate=bool(body and body.recreate))
    except NotificationsNotConfigured as exc:
        return JSONResponse({"status": "technical_failure", "error_category": exc.category}, status_code=503)
    except SubscriptionError as exc:
        return JSONResponse({"status": "technical_failure", "error_category": exc.category}, status_code=502)


def _sweep_unread() -> None:
    """Catch up on anything a lost notification left unread. Same path as /poll-once."""
    for row in _run_poll():
        _LOG.info("notification sweep status=%s", row.get("status"))


def _handle_graph_notification(message_ids: list[str], lifecycle: set[str]) -> None:
    if lifecycle & {"reauthorizationRequired", "subscriptionRemoved"}:
        try:
            ensure_subscription()
        except (NotificationsNotConfigured, SubscriptionError) as exc:
            _LOG.warning("subscription renewal after lifecycle event failed: %s", exc.category)
    if "missed" in lifecycle:
        try:
            _sweep_unread()
        except Exception:
            _LOG.exception("notification sweep failed")
    for message_id in message_ids:
        try:
            result = process_mailbox_message(mailbox_message_id=message_id)
            _LOG.info("notification processed status=%s", result.get("status"))
        except Exception:
            _LOG.exception("notification processing failed")


@app.post("/graph-notifications")
async def graph_notifications(request: Request, background: BackgroundTasks):
    """Graph change-notification webhook. Answers fast; the quote runs in the background."""
    if not notifications_configured():
        return JSONResponse({"detail": "graph_notifications_not_configured"}, status_code=503)

    token = request.query_params.get("validationToken")
    if token is not None:
        if not token or len(token) > _MAX_VALIDATION_TOKEN:
            return JSONResponse({"detail": "invalid_validation_token"}, status_code=400)
        return PlainTextResponse(token, headers={"X-Content-Type-Options": "nosniff"})

    raw = await request.body()
    if len(raw) > _MAX_NOTIFICATION_BYTES:
        return JSONResponse({"detail": "payload_too_large"}, status_code=413)
    try:
        notifications = parse_notifications(json.loads(raw))
    except ValueError:
        return JSONResponse({"detail": "invalid_notification"}, status_code=400)
    if not all(client_state_ok(item.client_state) for item in notifications):
        return JSONResponse({"detail": "unauthorized"}, status_code=401)

    message_ids = new_message_ids(notifications)
    lifecycle = lifecycle_events(notifications)
    if message_ids or lifecycle:
        background.add_task(_handle_graph_notification, message_ids, lifecycle)
    return JSONResponse({"accepted": len(message_ids)}, status_code=202)


def _filled(*names: str) -> bool:
    return all((os.getenv(name) or "").strip() for name in names)


def config_readiness() -> dict[str, bool]:
    """Booleans only. Callers must not add secret values to this payload."""
    bc = _filled("BC_TENANT_ID", "BC_CLIENT_ID") and (
        _filled("BC_CLIENT_SECRET") or _filled("BC_ACCESS_TOKEN")
    ) and (_filled("BC_COMPANY_ID") or _filled("BC_COMPANY_NAME_CONTAINS"))
    graph = _filled(
        "GRAPH_TENANT_ID",
        "GRAPH_CLIENT_ID",
        "GRAPH_CLIENT_SECRET",
        "QUOTEGROUND_MAILBOX_ADDRESS",
    )
    return {"bc": bc, "graph": graph, "openai": _filled("OPENAI_API_KEY")}


@app.get("/health")
def health():
    return {
        "ok": True,
        "send_enabled": False,
        "csv_enabled": False,
        "ready": config_readiness(),
    }

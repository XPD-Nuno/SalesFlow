"""Microsoft Graph change notifications for the dedicated mailbox (VPS mode).

Graph calls the public HTTPS endpoint when a message is created. The notification only names
the message; mvp.api hands the id to poc.mailbox_process, so the quoting path is unchanged.
A notification is trusted only when its clientState matches GRAPH_NOTIFICATION_CLIENT_STATE.
"""

from __future__ import annotations

import hmac
import logging
import os
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

from poc.graph_mail import GraphClient
from poc.settings import load_quoteground_settings

_LOG = logging.getLogger("quoteground.mailbox")

# Graph accepts at most 4230 minutes for mail subscriptions. Renewing daily leaves ~2 days of slack.
SUBSCRIPTION_MINUTES = 4200
MAX_NOTIFICATIONS_PER_REQUEST = 100
MAX_CLIENT_STATE_LENGTH = 128

HANDLED_LIFECYCLE_EVENTS = frozenset({"reauthorizationRequired", "subscriptionRemoved", "missed"})


class NotificationsNotConfigured(RuntimeError):
    def __init__(self, category: str):
        super().__init__(category)
        self.category = category


class SubscriptionError(RuntimeError):
    def __init__(self, category: str):
        super().__init__(category)
        self.category = category


@dataclass(frozen=True)
class Notification:
    client_state: str
    change_type: str
    lifecycle_event: str
    message_id: str


def notification_url() -> str:
    return (os.getenv("GRAPH_NOTIFICATION_URL") or "").strip()


def expected_client_state() -> str:
    return (os.getenv("GRAPH_NOTIFICATION_CLIENT_STATE") or "").strip()


def notifications_configured() -> bool:
    """The endpoint answers only when a clientState secret exists to verify against."""
    return bool(expected_client_state())


def require_subscription_settings() -> tuple[str, str, str]:
    """Return (mailbox, public https url, client state) or raise NotificationsNotConfigured."""
    settings = load_quoteground_settings()
    try:
        settings.require_configured_mailbox()
    except Exception as exc:
        raise NotificationsNotConfigured("mailbox_not_configured") from exc
    url = notification_url()
    if not url.lower().startswith("https://"):
        raise NotificationsNotConfigured("notification_url_not_https")
    state = expected_client_state()
    if not state:
        raise NotificationsNotConfigured("client_state_not_configured")
    if len(state) > MAX_CLIENT_STATE_LENGTH:
        raise NotificationsNotConfigured("client_state_too_long")
    return settings.mailbox_address, url, state


def client_state_ok(presented: str | None) -> bool:
    expected = expected_client_state()
    got = (presented or "").strip()
    if not expected or not got or len(got) != len(expected):
        return False
    return hmac.compare_digest(got, expected)


def _message_id(entry: dict) -> str:
    data = entry.get("resourceData")
    if isinstance(data, dict):
        mid = str(data.get("id") or "").strip()
        if mid:
            return mid
    resource = str(entry.get("resource") or "").strip().strip("/")
    parts = resource.split("/")
    if len(parts) >= 2 and parts[-2].lower() == "messages":
        return parts[-1]
    return ""


def parse_notifications(payload: object) -> list[Notification]:
    """Validate the envelope. Raises ValueError for a body that is not a Graph notification."""
    if not isinstance(payload, dict) or not isinstance(payload.get("value"), list):
        raise ValueError("not a notification collection")
    entries = payload["value"]
    if not entries or len(entries) > MAX_NOTIFICATIONS_PER_REQUEST:
        raise ValueError("unexpected notification count")
    parsed = []
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("notification is not an object")
        parsed.append(
            Notification(
                client_state=str(entry.get("clientState") or ""),
                change_type=str(entry.get("changeType") or "").lower(),
                lifecycle_event=str(entry.get("lifecycleEvent") or ""),
                message_id=_message_id(entry),
            )
        )
    return parsed


def new_message_ids(notifications: list[Notification]) -> list[str]:
    seen: dict[str, None] = {}
    for item in notifications:
        if item.lifecycle_event or item.change_type != "created" or not item.message_id:
            continue
        seen.setdefault(item.message_id, None)
    return list(seen)


def lifecycle_events(notifications: list[Notification]) -> set[str]:
    return {item.lifecycle_event for item in notifications if item.lifecycle_event in HANDLED_LIFECYCLE_EVENTS}


def _norm_resource(value: str) -> str:
    return (value or "").strip().strip("/").lower()


def _expiry(now: datetime | None) -> str:
    moment = (now or datetime.now(timezone.utc)) + timedelta(minutes=SUBSCRIPTION_MINUTES)
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.0000000Z")


def ensure_subscription(
    client: GraphClient | None = None,
    *,
    recreate: bool = False,
    now: datetime | None = None,
) -> dict:
    """Create the Inbox subscription, or extend it when it already exists. Idempotent.

    Returns status and expiry only. Subscription ids and the clientState never leave this module.
    """
    mailbox, url, state = require_subscription_settings()
    graph = client or GraphClient()
    resource = f"users/{quote(mailbox, safe='@')}/mailFolders/Inbox/messages"

    listing = graph.get("/subscriptions")
    if listing.get("error"):
        raise SubscriptionError("subscription_list_failed")
    mine = [
        item
        for item in listing.get("value") or []
        if _norm_resource(item.get("resource")) == _norm_resource(resource)
        and (item.get("notificationUrl") or "") == url
    ]

    if recreate:
        for item in mine:
            result = graph.delete(f"/subscriptions/{quote(str(item.get('id') or ''), safe='')}")
            if result.get("error") and result.get("status_code") != 404:
                raise SubscriptionError("subscription_delete_failed")
        mine = []

    expires = _expiry(now)
    if mine:
        keep, extras = mine[0], mine[1:]
        renewed = graph.patch(
            f"/subscriptions/{quote(str(keep.get('id') or ''), safe='')}",
            {"expirationDateTime": expires},
        )
        if not renewed.get("error"):
            for item in extras:
                graph.delete(f"/subscriptions/{quote(str(item.get('id') or ''), safe='')}")
            return {"status": "renewed", "expires_at": expires}
        if renewed.get("status_code") != 404:
            raise SubscriptionError("subscription_renew_failed")

    created = graph.post(
        "/subscriptions",
        {
            "changeType": "created",
            "notificationUrl": url,
            "lifecycleNotificationUrl": url,
            "resource": resource,
            "expirationDateTime": expires,
            "clientState": state,
        },
    )
    if created.get("error"):
        raise SubscriptionError("subscription_create_failed")
    return {"status": "created", "expires_at": expires}

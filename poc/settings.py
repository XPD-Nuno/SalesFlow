"""Central QuoteGround settings. Load once; do not scatter os.getenv in connectors."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


class SettingsError(RuntimeError):
    pass


@dataclass(frozen=True)
class QuoteGroundSettings:
    mailbox_address: str
    authorised_group_id: str
    auth_mode: str
    approved_senders_static: frozenset[str]
    internal_domains: frozenset[str]
    demo_sales_rep: str
    membership_cache_seconds: int
    graph_tenant_id: str
    graph_client_id: str
    graph_client_secret: str
    graph_scope_probe_mailbox: str
    mailbox_poll_enabled: bool

    def require_configured_mailbox(self) -> None:
        if not self.mailbox_address:
            raise SettingsError("QUOTEGROUND_MAILBOX_ADDRESS is required for mailbox polling.")
        if self.auth_mode == "entra_group" and not self.authorised_group_id:
            raise SettingsError(
                "QUOTEGROUND_AUTHORISED_GROUP_ID is required when QUOTEGROUND_AUTH_MODE=entra_group."
            )
        if not (self.graph_tenant_id and self.graph_client_id and self.graph_client_secret):
            raise SettingsError(
                "GRAPH_TENANT_ID, GRAPH_CLIENT_ID, and GRAPH_CLIENT_SECRET are required for mailbox polling."
            )

    def require_mailbox_for_poll(self) -> None:
        if not self.mailbox_poll_enabled:
            return
        self.require_configured_mailbox()


def _csv_set(name: str, default: str) -> frozenset[str]:
    raw = os.getenv(name) or default
    return frozenset(part.strip().lower().lstrip("@") for part in raw.split(",") if part.strip())


def load_quoteground_settings() -> QuoteGroundSettings:
    cache_raw = os.getenv("QUOTEGROUND_MEMBERSHIP_CACHE_SECONDS") or "60"
    try:
        cache_seconds = max(0, int(cache_raw))
    except ValueError:
        cache_seconds = 60
    poll = (os.getenv("QUOTEGROUND_MAILBOX_POLL") or "").strip().lower() in {"1", "true", "yes"}
    auth_mode = (os.getenv("QUOTEGROUND_AUTH_MODE") or "static").strip().lower()
    if auth_mode not in {"static", "entra_group"}:
        auth_mode = "static"
    return QuoteGroundSettings(
        mailbox_address=(os.getenv("QUOTEGROUND_MAILBOX_ADDRESS") or "").strip().lower(),
        authorised_group_id=(os.getenv("QUOTEGROUND_AUTHORISED_GROUP_ID") or "").strip(),
        auth_mode=auth_mode,
        approved_senders_static=_csv_set("QUOTEGROUND_APPROVED_SENDERS", "sales.rep@example.test"),
        internal_domains=_csv_set("QUOTEGROUND_INTERNAL_DOMAINS", ""),
        demo_sales_rep=(os.getenv("QUOTEGROUND_DEMO_SALES_REP") or "sales.rep@example.test").strip().lower(),
        membership_cache_seconds=min(cache_seconds, 120),
        graph_tenant_id=(os.getenv("GRAPH_TENANT_ID") or "").strip(),
        graph_client_id=(os.getenv("GRAPH_CLIENT_ID") or "").strip(),
        graph_client_secret=(os.getenv("GRAPH_CLIENT_SECRET") or "").strip(),
        graph_scope_probe_mailbox=(os.getenv("QUOTEGROUND_RBAC_NEGATIVE_MAILBOX") or "").strip().lower(),
        mailbox_poll_enabled=poll,
    )

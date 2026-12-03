"""Who may request QuoteGround processing. Fail closed if the provider cannot answer."""

from __future__ import annotations

import time
from typing import Callable

from poc.email_ports import AuthzDecision, AuthorisationProvider
from poc.settings import QuoteGroundSettings, load_quoteground_settings


class StaticListAuthorisation:
    """Synthetic and unit-test mode only. Not the production authorisation source."""

    def __init__(self, allowed: frozenset[str]):
        self.allowed = {addr.lower() for addr in allowed}

    def decide(self, authenticated_sender: str) -> AuthzDecision:
        sender = (authenticated_sender or "").strip().lower()
        if sender in self.allowed:
            return AuthzDecision(True, "static_allowlist")
        return AuthzDecision(False, "not_on_static_allowlist")


class EntraGroupAuthorisation:
    """Microsoft Entra security group (assigned membership). Graph checkMemberGroups is transitive."""

    def __init__(
        self,
        settings: QuoteGroundSettings,
        graph_post: Callable[..., dict] | None = None,
        graph_get: Callable[..., dict] | None = None,
    ):
        self.settings = settings
        self.graph_post = graph_post
        self.graph_get = graph_get

    def decide(self, authenticated_sender: str) -> AuthzDecision:
        sender = (authenticated_sender or "").strip().lower()
        group_id = self.settings.authorised_group_id
        if not group_id:
            return AuthzDecision(False, "missing_authorised_group_id", unavailable=True)
        if not self.graph_post or not self.graph_get:
            return AuthzDecision(False, "graph_not_configured", unavailable=True)
        try:
            user = self.graph_get(
                f"/users/{sender}",
                params={"$select": "id,mail,userPrincipalName"},
            )
        except Exception:
            return AuthzDecision(False, "user_lookup_failed", unavailable=True)
        if not user or user.get("error"):
            status = (user or {}).get("status_code")
            if status == 404:
                return AuthzDecision(False, "not_an_entra_user")
            return AuthzDecision(False, "user_lookup_failed", unavailable=True)
        upn = str(user.get("userPrincipalName") or sender)
        if "#ext#" in upn.lower() or "#ext#" in sender:
            return AuthzDecision(False, "guest_or_external_account")
        user_id = user.get("id")
        if not user_id:
            return AuthzDecision(False, "user_lookup_failed", unavailable=True)
        try:
            payload = self.graph_post(
                f"/users/{user_id}/checkMemberGroups",
                json_body={"groupIds": [group_id]},
            )
        except Exception:
            return AuthzDecision(False, "membership_check_failed", unavailable=True)
        members = payload.get("value") if isinstance(payload, dict) else None
        if members is None and payload.get("error"):
            return AuthzDecision(False, "membership_check_failed", unavailable=True)
        if group_id in (members or []):
            return AuthzDecision(True, "entra_group_member")
        return AuthzDecision(False, "not_in_authorised_group")


class CachedAuthorisation:
    """Short TTL so a removed member loses access quickly. Default 60 seconds, max 120."""

    def __init__(self, inner: AuthorisationProvider, ttl_seconds: int):
        self.inner = inner
        self.ttl = max(0, ttl_seconds)
        self._cache: dict[str, tuple[float, AuthzDecision]] = {}

    def decide(self, authenticated_sender: str) -> AuthzDecision:
        sender = (authenticated_sender or "").strip().lower()
        if self.ttl == 0:
            return self.inner.decide(sender)
        now = time.monotonic()
        hit = self._cache.get(sender)
        if hit and now - hit[0] < self.ttl and not hit[1].unavailable:
            return hit[1]
        decision = self.inner.decide(sender)
        if not decision.unavailable:
            self._cache[sender] = (now, decision)
        else:
            self._cache.pop(sender, None)
        return decision


def build_authorisation_provider(
    settings: QuoteGroundSettings | None = None,
    *,
    graph_post=None,
    graph_get=None,
) -> AuthorisationProvider:
    cfg = settings or load_quoteground_settings()
    if cfg.auth_mode == "entra_group":
        entra = EntraGroupAuthorisation(cfg, graph_post=graph_post, graph_get=graph_get)
        return CachedAuthorisation(entra, cfg.membership_cache_seconds)
    return StaticListAuthorisation(cfg.approved_senders_static)

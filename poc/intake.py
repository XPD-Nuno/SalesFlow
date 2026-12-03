"""Mailbox intake: authenticated sender, duplicates, loop protection."""

from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol

from poc.policy import (
    QUOTEGROUND_MARKER,
    QUOTEGROUND_SUBJECT_PREFIXES,
    internal_domains,
    mailbox_address,
)
from poc.email_ports import AuthorisationProvider
from poc.authz import build_authorisation_provider

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STORE = ROOT / "data" / "processed_message_ids.local.json"

AUTO_HEADERS = ("auto-submitted", "x-auto-response-suppress")
AUTO_SUBJECT = re.compile(r"\b(out of office|automatic reply|delivery status|undeliverable)\b", re.I)


@dataclass
class IncomingMessage:
    authenticated_sender: str
    subject: str
    body: str
    mailbox_message_id: str
    received_at: str = ""
    internet_message_id: str = ""
    conversation_id: str = ""
    mailbox: str = ""
    original_customer_sender: str | None = None
    customer_reference: str | None = None
    attachments: list[dict] = field(default_factory=list)
    headers: dict[str, str] = field(default_factory=dict)
    is_quoteground_generated: bool = False

    @property
    def sender_norm(self) -> str:
        return (self.authenticated_sender or "").strip().lower()

    @property
    def duplicate_key(self) -> str:
        iid = (self.internet_message_id or "").strip()
        if iid:
            return f"iid:{iid}"
        mid = (self.mailbox_message_id or "").strip()
        if mid:
            return f"mid:{mid}"
        digest = hashlib.sha256(
            f"{self.sender_norm}|{self.subject}|{self.body[:2000]}".encode("utf-8")
        ).hexdigest()
        return f"hash:{digest}"


def default_store_path() -> Path:
    """JSON dedupe file. QUOTEGROUND_PROCESSED_STORE may be absolute or repo-relative."""
    raw = (os.getenv("QUOTEGROUND_PROCESSED_STORE") or "").strip()
    if not raw:
        return DEFAULT_STORE
    path = Path(raw)
    if not path.is_absolute():
        path = ROOT / path
    return path


class DedupeBackend(Protocol):
    """File today. A SQLite or Postgres class can implement the same five methods."""

    def seen(self, key: str) -> bool: ...

    def remember(self, key: str) -> None: ...

    def forget(self, key: str) -> None: ...

    def attempts(self, key: str) -> int: ...

    def record_attempt(self, key: str) -> int: ...


class MemoryDedupe:
    def __init__(self, memory: set[str]):
        self.memory = memory
        self._attempts: dict[str, int] = {}

    def seen(self, key: str) -> bool:
        return key in self.memory

    def remember(self, key: str) -> None:
        self.memory.add(key)

    def forget(self, key: str) -> None:
        self.memory.discard(key)

    def attempts(self, key: str) -> int:
        return self._attempts.get(key, 0)

    def record_attempt(self, key: str) -> int:
        count = self.attempts(key) + 1
        self._attempts[key] = count
        return count


class JsonFileDedupe:
    """Atomic JSON file. Ids are terminal; attempts survive forget so retries stay bounded."""

    def __init__(self, path: Path):
        self.path = path
        self._ids: set[str] = set()
        self._attempts: dict[str, int] = {}
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            return
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return
        if not isinstance(payload, dict):
            return
        self._ids.update(str(item) for item in (payload.get("ids") or []))
        raw_attempts = payload.get("attempts") or {}
        if isinstance(raw_attempts, dict):
            for key, value in raw_attempts.items():
                try:
                    self._attempts[str(key)] = int(value)
                except (TypeError, ValueError):
                    continue

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"ids": sorted(self._ids), "attempts": dict(sorted(self._attempts.items()))}
        temporary = self.path.with_suffix(self.path.suffix + ".tmp")
        temporary.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        os.replace(temporary, self.path)

    def seen(self, key: str) -> bool:
        return key in self._ids

    def remember(self, key: str) -> None:
        self._ids.add(key)
        self._save()

    def forget(self, key: str) -> None:
        self._ids.discard(key)
        self._save()

    def attempts(self, key: str) -> int:
        return self._attempts.get(key, 0)

    def record_attempt(self, key: str) -> int:
        count = self.attempts(key) + 1
        self._attempts[key] = count
        self._save()
        return count


class ProcessedStore:
    def __init__(
        self,
        path: Path | None = None,
        memory: set[str] | None = None,
        backend: DedupeBackend | None = None,
    ):
        if backend is not None:
            self._backend = backend
            self.path = None
            self.memory = set()
        elif path is not None:
            file_backend = JsonFileDedupe(path)
            if memory is not None:
                file_backend._ids.update(memory)
                memory.clear()
                memory.update(file_backend._ids)
            self._backend = file_backend
            self.path = path
            self.memory = file_backend._ids
        else:
            mem = memory if memory is not None else set()
            self._backend = MemoryDedupe(mem)
            self.path = None
            self.memory = mem

    def seen(self, key: str) -> bool:
        return self._backend.seen(key)

    def remember(self, key: str) -> None:
        self._backend.remember(key)

    def forget(self, key: str) -> None:
        self._backend.forget(key)

    def attempts(self, key: str) -> int:
        return self._backend.attempts(key)

    def record_attempt(self, key: str) -> int:
        return self._backend.record_attempt(key)

    def mark_sent(self, key: str) -> None:
        """Terminal success. Call this before mark-as-read."""
        self._backend.remember(key)


def open_processed_store() -> ProcessedStore:
    return ProcessedStore(path=default_store_path())


def _header(headers: dict[str, str], name: str) -> str:
    wanted = name.lower()
    for key, value in (headers or {}).items():
        if str(key).lower() == wanted:
            return str(value)
    return ""


def looks_like_quoteground_mail(message: IncomingMessage) -> bool:
    mailbox = mailbox_address()
    if mailbox and message.sender_norm == mailbox:
        return True
    if message.is_quoteground_generated:
        return True
    if _header(message.headers, "x-quoteground-internal").lower() in {"true", "1", "yes"}:
        return True
    if QUOTEGROUND_MARKER.lower() in json.dumps(message.headers).lower():
        return True
    subject = message.subject or ""
    return any(subject.startswith(prefix) for prefix in QUOTEGROUND_SUBJECT_PREFIXES)


def looks_like_auto_reply(message: IncomingMessage) -> bool:
    auto = _header(message.headers, "auto-submitted")
    if auto and auto.lower() not in {"no", ""}:
        return True
    if AUTO_SUBJECT.search(message.subject or ""):
        return True
    return False


def sender_domain(address: str) -> str:
    if "@" not in address:
        return ""
    return address.rsplit("@", 1)[-1].lower()


def validate_intake(
    message: IncomingMessage,
    store: ProcessedStore | None = None,
    authorizer: AuthorisationProvider | None = None,
) -> dict[str, Any]:
    """Gate before classification. Does not use the From: line inside forwarded bodies."""
    expected_mailbox = mailbox_address()
    mailbox = (message.mailbox or expected_mailbox).strip().lower()
    sender = message.sender_norm
    if expected_mailbox and mailbox and mailbox != expected_mailbox:
        return {"ok": False, "state": "sender_rejected", "reason": "wrong_mailbox", "query_bc": False, "send_internal": False}
    if looks_like_quoteground_mail(message):
        return {
            "ok": False,
            "state": "duplicate_skipped",
            "reason": "quoteground_loop",
            "query_bc": False,
            "send_internal": False,
        }
    if looks_like_auto_reply(message):
        return {
            "ok": False,
            "state": "sender_rejected",
            "reason": "auto_reply",
            "query_bc": False,
            "send_internal": False,
        }
    if store and store.seen(message.duplicate_key):
        return {
            "ok": False,
            "state": "duplicate_skipped",
            "reason": "duplicate",
            "query_bc": False,
            "send_internal": False,
        }
    allowed_domains = internal_domains()
    if allowed_domains:
        domain = sender_domain(sender)
        if domain not in allowed_domains:
            return {
                "ok": False,
                "state": "sender_rejected",
                "reason": "external_sender",
                "query_bc": False,
                "send_internal": False,
            }
    auth = authorizer or build_authorisation_provider()
    decision = auth.decide(sender)
    if decision.unavailable:
        return {
            "ok": False,
            "state": "sender_rejected",
            "reason": decision.reason or "authorisation_unavailable",
            "query_bc": False,
            "send_internal": False,
        }
    if not decision.authorised:
        return {
            "ok": False,
            "state": "sender_rejected",
            "reason": decision.reason or "unauthorised_internal_sender",
            "query_bc": False,
            "send_internal": False,
        }
    return {"ok": True, "state": "received", "reason": None, "query_bc": False, "send_internal": False}


def extract_original_customer(body: str) -> str | None:
    """Best-effort original From in forwarded history. Never used as a recipient."""
    match = re.search(r"^From:\s*.*?([A-Z0-9._%+\-]+@[A-Z0-9.\-]+\.[A-Z]{2,})", body or "", re.I | re.M)
    if match:
        return match.group(1).lower()
    return None


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()

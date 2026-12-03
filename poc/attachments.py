"""Safe attachment handling. No macros, archives, or executables."""

from __future__ import annotations

import base64

from poc.attachment_extract import AttachmentExtractError, extract_attachment_text
from poc.policy import (
    ALLOWED_ATTACHMENT_SUFFIXES,
    DENIED_ATTACHMENT_SUFFIXES,
    MAX_ATTACHMENT_BYTES,
    MAX_ATTACHMENTS,
)


def _suffix(name: str) -> str:
    lower = (name or "unnamed").lower()
    if "." not in lower:
        return ""
    return "." + lower.rsplit(".", 1)[-1]


def _raw_bytes(item: dict) -> bytes | None:
    raw = item.get("content_bytes")
    if isinstance(raw, bytes):
        return raw
    content = item.get("content")
    if isinstance(content, bytes):
        return content
    if isinstance(content, str) and item.get("content_is_base64"):
        try:
            return base64.b64decode(content)
        except (ValueError, TypeError):
            return None
    text = item.get("text")
    if isinstance(text, bytes):
        return text
    if isinstance(text, str):
        return text.encode("utf-8")
    if isinstance(content, str):
        return content.encode("utf-8")
    return None


def inspect_attachments(attachments: list[dict] | None) -> dict:
    """Return extracted plain text or a blocking rejection.

    Malware scanning is not implemented in this repo. Production depends on
    Exchange Online Protection / Microsoft 365 Defender on the dedicated mailbox.
    Extracted text is untrusted customer-request input, never catalogue evidence.
    """
    items = list(attachments or [])
    if len(items) > MAX_ATTACHMENTS:
        return {
            "ok": False,
            "reason": "too_many_attachments",
            "rejected": [str(item.get("filename") or "unnamed") for item in items],
            "text": "",
            "notes": [],
        }
    texts: list[str] = []
    notes: list[str] = []
    for item in items:
        name = str(item.get("filename") or "unnamed")
        suffix = _suffix(name)
        data = _raw_bytes(item)
        size = int(item.get("size") or (len(data) if data is not None else 0))
        if suffix in DENIED_ATTACHMENT_SUFFIXES or suffix not in ALLOWED_ATTACHMENT_SUFFIXES:
            return {
                "ok": False,
                "reason": "unsupported_or_unsafe_type",
                "rejected": [name],
                "text": "",
                "notes": [],
            }
        if bool(item.get("password_protected")) or bool(item.get("executable")):
            return {
                "ok": False,
                "reason": "unsafe_attachment",
                "rejected": [name],
                "text": "",
                "notes": [],
            }
        if size > MAX_ATTACHMENT_BYTES:
            return {
                "ok": False,
                "reason": "too_large",
                "rejected": [name],
                "text": "",
                "notes": [],
            }
        if data is None:
            return {
                "ok": False,
                "reason": "unreadable",
                "rejected": [name],
                "text": "",
                "notes": [],
            }
        try:
            extracted = extract_attachment_text(name, data)
        except AttachmentExtractError as exc:
            return {
                "ok": False,
                "reason": exc.reason,
                "rejected": [name],
                "text": "",
                "notes": [],
            }
        texts.append(f"[attachment:{name}]\n{extracted}")
        notes.append(f"{name}: text extracted as untrusted customer request (not catalogue evidence).")
    return {"ok": True, "reason": None, "rejected": [], "text": "\n\n".join(texts), "notes": notes}

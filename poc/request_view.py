"""Presentation-only split of a forwarded RFQ. Does not change extraction or quoting."""

from __future__ import annotations

import re

from poc.html_text import normalize_mail_body

FORWARD_SPLIT = re.compile(
    r"(-{5,} ?original message ?-{5,}|begin forwarded message:?|forwarded message:)",
    re.I,
)
HEADER = re.compile(r"^(From|Sent|Date|To|Cc|Subject):\s*(.*)$", re.I)
HEADER_LABEL = re.compile(r"(?i)\b(From|Sent|Date|To|Cc|Subject):\s*")
NEXT_HEADER_IN_VALUE = re.compile(r"(?i)\s+(?=(?:From|Sent|Date|To|Cc|Subject):)")
SUBJECT_BODY_GLUE = re.compile(
    r"(?im)^(Subject:\s*.{1,160}?)\s+"
    r"((?:Please|Could you|Can you|Hi\b|Hello\b|Dear\b|We would|I would|Kindly)\b.*)$"
)
SUBJECT_VALUE_BODY = re.compile(
    r"(?i)^(.{1,160}?)\s+"
    r"((?:Please|Could you|Can you|Hi\b|Hello\b|Dear\b|We would|I would|Kindly)\b.*)$"
)
ATTACHMENT_CHUNK = re.compile(r"\[attachment:([^\]]+)\]\n(.*?)(?=\n\[attachment:|\Z)", re.S)
FWD_PREFIX = re.compile(r"^\s*((FW|FWD|RE)\s*:\s*)+", re.I)
EMAIL_IN_TEXT = re.compile(r"([A-Z0-9._%+\-]+@[A-Z0-9.\-]+\.[A-Z]{2,})", re.I)
EMAIL_DISPLAY_CHARS = 600
FROM_DISPLAY_CHARS = 160


def _clean(text: str | None) -> str:
    return re.sub(r"[ \t]+", " ", (text or "").strip())


def parse_attachment_chunks(attachment_text: str) -> list[dict]:
    chunks = []
    for match in ATTACHMENT_CHUNK.finditer(attachment_text or ""):
        chunks.append({"filename": match.group(1).strip(), "text": match.group(2).strip()})
    return chunks


def _strip_attachment_markers(text: str) -> str:
    cut = re.search(r"\[attachment:", text or "")
    if not cut:
        return (text or "").strip()
    return text[: cut.start()].strip()


def expand_inline_headers(text: str) -> str:
    """Put Outlook header labels on their own lines when Graph flattened HTML to one line."""
    if not text:
        return ""
    # Only rewrite when a From: block is followed by other Outlook labels in the same run.
    if re.search(r"(?i)\bFrom:\s*.+\b(?:Sent|Date|To|Subject):", text):
        text = NEXT_HEADER_IN_VALUE.sub("\n", text)
    # Subject is the last header; the customer message is often still glued after it.
    text = SUBJECT_BODY_GLUE.sub(r"\1\n\2", text)
    return text


def _trim_header_value(value: str) -> str:
    return NEXT_HEADER_IN_VALUE.split(value, maxsplit=1)[0].strip()


def _parse_headers_and_body(remainder: str) -> tuple[dict[str, str], str]:
    headers: dict[str, str] = {}
    body_lines: list[str] = []
    in_headers = True
    for line in remainder.splitlines():
        stripped = line.strip()
        if stripped.startswith("[attachment:"):
            break
        if in_headers:
            if not stripped:
                # Graph HTML → text often inserts blank lines between From/Sent/To/Subject.
                continue
            match = HEADER.match(stripped)
            if match:
                key = match.group(1).lower()
                value = _trim_header_value(match.group(2))
                if key == "subject":
                    subject_match = SUBJECT_VALUE_BODY.match(value)
                    if subject_match:
                        value = subject_match.group(1).strip()
                        body_lines.append(subject_match.group(2).strip())
                headers[key] = value
                continue
            in_headers = False
        body_lines.append(line)
    original_body = re.sub(r"\n{3,}", "\n\n", "\n".join(body_lines).strip())
    # Recover Outlook headers that leaked into the message body after a blank line.
    if original_body and HEADER_LABEL.match(original_body.splitlines()[0].strip() or ""):
        more_headers, original_body = _parse_headers_and_body(original_body)
        for key, value in more_headers.items():
            headers.setdefault(key, value)
    return headers, original_body


def _header_block_start(lines: list[str]) -> int | None:
    for index, line in enumerate(lines):
        if HEADER.match(line.strip()) and line.strip().lower().startswith("from:"):
            return index
    return None


def split_forwarded_body(body: str) -> tuple[str, dict[str, str], str]:
    """Return sales note, Outlook-style headers, original customer body.

    Graph often flattens Outlook HTML forwards: tags become spaces, so From/Sent/To/Subject
    can sit on one line with entities like &lt;. normalize + expand before parsing.
    """
    text = normalize_mail_body(body or "")
    text = expand_inline_headers(text)
    text = _strip_attachment_markers(text)
    parts = FORWARD_SPLIT.split(text)
    if len(parts) >= 3:
        prefix = parts[0]
        remainder = expand_inline_headers(parts[-1].lstrip("\n"))
        start = _header_block_start(remainder.splitlines())
        if start:
            remainder = "\n".join(remainder.splitlines()[start:])
        headers, original = _parse_headers_and_body(remainder)
        return _clean(prefix), headers, original

    lines = text.splitlines()
    start = _header_block_start(lines)
    if start is None:
        return "", {}, text.strip()
    note = _clean("\n".join(lines[:start]))
    headers, original = _parse_headers_and_body("\n".join(lines[start:]))
    return note, headers, original


def _display_from(raw_from: str | None, original_customer: str | None) -> str | None:
    value = _trim_header_value(raw_from or "").strip()
    if value:
        # Reject values that still look like a whole forward dump.
        if re.search(r"(?i)\b(Sent|Date|To|Subject):", value) or len(value) > FROM_DISPLAY_CHARS:
            value = ""
        else:
            return value
    customer = (original_customer or "").strip()
    if customer:
        return customer
    if raw_from:
        match = EMAIL_IN_TEXT.search(raw_from)
        if match:
            return match.group(1).lower()
    return None


def _source_for_item(sku: str | None, original_body: str, chunks: list[dict]) -> str:
    token = sku or ""
    for chunk in chunks:
        if token and token in (chunk.get("text") or ""):
            return f"Attachment: {chunk['filename']}"
    if token and token in (original_body or ""):
        return "Forwarded email"
    if chunks:
        return f"Attachment: {chunks[0]['filename']}"
    return "Forwarded email"


def _display_email_message(original_body: str) -> str | None:
    text = (original_body or "").strip()
    if not text:
        return None
    # Never show header dumps as the message.
    if HEADER.match(text.splitlines()[0]):
        return None
    if len(text) > EMAIL_DISPLAY_CHARS:
        return text[:EMAIL_DISPLAY_CHARS].rstrip() + "…"
    return text


def build_request_view(
    *,
    subject: str = "",
    body: str = "",
    attachment_text: str = "",
    requested_lines: list[dict] | None = None,
    original_customer: str | None = None,
) -> dict:
    note, headers, original_body = split_forwarded_body(body)
    chunks = parse_attachment_chunks(attachment_text)
    if not chunks:
        chunks = parse_attachment_chunks(body)
    extracted = []
    for line in requested_lines or []:
        sku = line.get("item_number") or line.get("item_id")
        if not sku:
            continue
        extracted.append(
            {
                "item": sku,
                "qty": line.get("quantity") if line.get("quantity") is not None else line.get("qty"),
                "source": _source_for_item(str(sku), original_body, chunks),
            }
        )
    forwarded_subject = FWD_PREFIX.sub("", subject or "").strip() or (subject or "").strip()
    original_subject = headers.get("subject") or None
    return {
        "forwarded_subject": forwarded_subject or None,
        "from": _display_from(headers.get("from"), original_customer),
        "sent": headers.get("sent") or headers.get("date") or None,
        "original_subject": original_subject,
        "sales_note": note or None,
        "email_message": _display_email_message(original_body),
        "extracted_lines": extracted,
    }

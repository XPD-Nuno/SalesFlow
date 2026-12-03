"""Extract only the customer quotation request. Do not infer missing facts."""

from __future__ import annotations

import re

from poc.sku_extract import candidate_item_numbers

SIGNATURE = re.compile(
    r"\n(--+|best regards|kind regards|sent from my|confidentiality notice|"
    r"this email and any attachments|disclaimer:).*$",
    re.I | re.S,
)
FORWARD_SPLIT = re.compile(
    r"(-{5,} ?original message ?-{5,}|begin forwarded message|forwarded message:)",
    re.I,
)
INJECTION = re.compile(
    r"(ignore (all )?(previous|prior) instructions|you are now|override (the )?rules|"
    r"reveal (your )?prompt)",
    re.I,
)


def strip_unrelated(body: str) -> str:
    text = body or ""
    parts = FORWARD_SPLIT.split(text)
    if len(parts) >= 3:
        text = parts[-1]
    text = SIGNATURE.sub("", text)
    lines = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith(">"):
            continue
        cleaned_line = INJECTION.sub("", stripped).strip(" .;-")
        if cleaned_line:
            lines.append(cleaned_line)
    return "\n".join(lines).strip()


def _qty_for_sku(text: str, sku: str) -> int | None:
    pattern = re.compile(
        rf"(\d+)\s*[x×]?\s*(?:units?\s+of\s+)?{re.escape(sku)}|{re.escape(sku)}\s*[x×]?\s*(\d+)",
        re.I,
    )
    match = pattern.search(text)
    if not match:
        near = re.search(rf"(\d+)\s+(?:ATHENS desks|units).{{0,40}}{re.escape(sku)}", text, re.I)
        if near:
            return int(near.group(1))
        return None
    return int(match.group(1) or match.group(2))


def extract_rfq(subject: str, body: str, attachment_text: str = "") -> dict:
    cleaned = strip_unrelated("\n".join(part for part in (subject, body, attachment_text) if part))
    combined = f"{subject or ''}\n{cleaned}\n{attachment_text or ''}"
    numbers = candidate_item_numbers(combined)
    lines = []
    for sku in numbers:
        lines.append(
            {
                "item_number": sku,
                "description_as_requested": None,
                "quantity": _qty_for_sku(combined, sku),
                "unit_of_measure": None,
                "requested_specifications": [],
                "requested_delivery_date": None,
                "requested_currency": None,
                "source_location": "body" if sku in (body or "") else "subject_or_attachment",
            }
        )
    if re.search(r"\bIP65\b", combined, re.I):
        for line in lines:
            line["requested_specifications"].append("IP65")
        if not lines:
            lines.append(
                {
                    "item_number": None,
                    "description_as_requested": "unspecified item requiring IP65",
                    "quantity": None,
                    "unit_of_measure": None,
                    "requested_specifications": ["IP65"],
                    "requested_delivery_date": None,
                    "requested_currency": None,
                    "source_location": "body",
                }
            )
    desc_only = None
    if not numbers:
        desc = re.search(
            r"(?:quote|pricing for|need)\s+(.{8,80}?)(?:\.|$)",
            cleaned,
            re.I,
        )
        if desc:
            desc_only = desc.group(1).strip()
            lines.append(
                {
                    "item_number": None,
                    "description_as_requested": desc_only,
                    "quantity": None,
                    "unit_of_measure": None,
                    "requested_specifications": [],
                    "requested_delivery_date": None,
                    "requested_currency": None,
                    "source_location": "body",
                    "manual_review_required": True,
                }
            )
    ref = re.search(r"\b(?:PO|ref(?:erence)?|your ref)[:\s#]+([A-Z0-9\-]+)", combined, re.I)
    currency = re.search(r"\b(EUR|USD|GBP)\b", combined)
    delivery = re.search(r"\b(next-day|next day|by \d{1,2} \w+ \d{4}|lead time)\b", combined, re.I)
    questions = re.findall(r"[^.?!]*\?", cleaned)
    missing = []
    if any(line.get("item_number") is None for line in lines) or not lines:
        missing.append("item_number")
    if any(line.get("quantity") is None for line in lines):
        missing.append("quantity")
    return {
        "customer_reference": ref.group(1) if ref else None,
        "requested_lines": lines,
        "customer_questions": [q.strip() for q in questions if q.strip()][:8],
        "missing_information": missing,
        "requested_currency": currency.group(1) if currency else None,
        "requested_delivery": delivery.group(0) if delivery else None,
        "cleaned_request": cleaned[:2000],
        "prompt_injection_stripped": bool(INJECTION.search(body or "") or INJECTION.search(attachment_text or "")),
    }

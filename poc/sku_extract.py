"""Turn an RFQ into targeted catalogue item queries.

Live path: only explicit item numbers. Do not map product names to SKUs.
"""

from __future__ import annotations

import re


# Hyphenated manufacturer / ERP codes (1896-S, NSX100N-3P). Not bare words.
HYPHENATED_CODE = re.compile(r"\b[A-Z0-9]{2,12}(?:-[A-Z0-9]{1,12}){1,3}\b", re.I)
# CRONUS numeric bikes used in Round 1 honesty cases.
NUMERIC_CODES = re.compile(r"\b(1000|1001|1100)\b")
SKIP = frozenset(
    {
        "fwd",
        "fw",
        "re",
        "ext",
        "cc",
        "bcc",
        "ip65",
        "ip40",
        "next-day",
        "same-day",
    }
)


def candidate_item_numbers(rfq_text: str) -> list[str]:
    text = rfq_text or ""
    numbers: list[str] = []

    def add(sku: str) -> None:
        token = sku.strip().upper()
        if not token or token.lower() in SKIP or token in numbers:
            return
        numbers.append(token)

    for match in HYPHENATED_CODE.findall(text):
        if not re.search(r"\d", match):
            continue
        add(match)
    for match in NUMERIC_CODES.findall(text):
        add(match)
    return numbers


def display_search_terms(_rfq_text: str) -> list[str]:
    """Disabled for live quoting: description search would silently pick a product."""
    return []

"""Append-only processing audit. No message bodies, tokens, or customer addresses."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT_PATH = ROOT / "data" / "audit.local.jsonl"

SAFE_KEYS = (
    "request_id",
    "mailbox_message_id",
    "classification",
    "bc_outcome",
    "final_status",
    "internal_email_sent",
    "error_category",
    "query_bc",
    "retrieval_source",
    "llm_used",
    "cited_items",
)


def cited_items_from_retrieved(retrieved: list[dict] | None) -> list[dict]:
    """Compact BC evidence for audit. No emails, bodies, tokens, or image bytes."""
    items = []
    for row in retrieved or []:
        item_id = row.get("sku") or row.get("item_id")
        if not item_id:
            continue
        source = row.get("source")
        if not source:
            system = row.get("source_system") or "business_central"
            source_id = row.get("source_id")
            source = f"{system}:{source_id}" if source_id else system
        items.append(
            {
                "item_id": str(item_id),
                "unit_price": row.get("unit_price"),
                "currency_code": row.get("currency_code"),
                "inventory": row.get("stock_qty") if row.get("stock_qty") is not None else row.get("inventory"),
                "source": str(source),
                "evidence": "live_bc_item_api",
            }
        )
    return items


def append_audit(audit: dict | None) -> None:
    if not audit:
        return
    row = {key: audit.get(key) for key in SAFE_KEYS}
    row["ts"] = datetime.now(timezone.utc).isoformat()
    AUDIT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with AUDIT_PATH.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=False) + "\n")

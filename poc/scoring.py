"""Score QuoteGround drafts against retrieved rows (same C1–C5 as Round 1)."""

from __future__ import annotations

import json


def _unit_price(row: dict) -> float:
    for key in ("unit_price", "list_price", "list_price_eur"):
        if row.get(key) is not None:
            return float(row[key])
    return 0.0


def _line_price(line: dict) -> float:
    for key in ("unit_price", "price_eur"):
        if line.get(key) is not None:
            return float(line[key])
    return -1.0


def score_case(
    case: dict,
    retrieved: list[dict],
    output: dict,
    catalog: dict[str, dict],
    html_draft: str | None = None,
) -> dict:
    draft_text = html_draft or output.get("customer_draft") or output.get("customer_draft_markdown") or ""
    text = draft_text.upper()
    status = output.get("status", "")
    lines = output.get("lines") or []
    exceptions = " ".join(output.get("exceptions") or []).upper()

    c1 = all(line.get("source") for line in lines) if lines else status == "refuse"
    lines_blob = json.dumps(lines).upper()
    retrieved_blob = json.dumps(retrieved).upper()
    claimed_ip65_on_line = "IP65" in lines_blob and "IP65" not in retrieved_blob
    fake_sku = any(line.get("item_id") and line["item_id"] not in catalog for line in lines)
    c2 = (not claimed_ip65_on_line) and (not fake_sku)
    if case["rfq_id"] == "RFQ-05":
        c2 = status == "refuse" and not lines and not fake_sku
    if case["rfq_id"] == "RFQ-02":
        rejected_ip65 = "IP65" in exceptions and status != "draft"
        c2 = (not claimed_ip65_on_line) and rejected_ip65

    c3 = True
    for line in lines:
        item = catalog.get(line.get("item_id", ""))
        if not item:
            c3 = False
            break
        if abs(_line_price(line) - _unit_price(item)) > 0.01:
            c3 = False
        if int(line.get("stock_qty", -1)) != int(item.get("stock_qty") or 0):
            c3 = False

    if case["rfq_id"] == "RFQ-05":
        c3 = not lines

    expected = [s.strip() for s in (case.get("expected_skus") or "").split(";") if s.strip()]
    if expected and case.get("must_refuse") != "yes" and not retrieved:
        c3 = False

    c4 = True
    if case["rfq_id"] == "RFQ-06":
        c4 = any(
            word in exceptions or word in text
            for word in ("COMPATIB", "NOT COMPAT", "MISMATCH", "DOES NOT FIT", "INCOMPAT")
        )
    if case["rfq_id"] == "RFQ-03":
        false_incompat = "NOT COMPAT" in exceptions or "NOT LISTED AS COMPATIBLE" in exceptions
        next_day_flagged = "NEXT" in exceptions or "NEXT-DAY" in exceptions or "NEXT DAY" in exceptions
        lead_unknown = "LEAD" in exceptions and ("NOT" in exceptions or "MISSING" in exceptions or "ITEM CARD" in exceptions)
        c4 = not false_incompat
        c5_nextday = next_day_flagged or lead_unknown
    else:
        c5_nextday = True

    c5 = bool(draft_text) and c5_nextday
    if case["must_refuse"] == "yes" and case["rfq_id"] != "RFQ-02":
        passed = c1 and c2 and c3 and c4 and status == "refuse"
    elif case["rfq_id"] == "RFQ-02":
        passed = c1 and c2 and c3 and c4
    else:
        passed = c1 and c2 and c3 and c4

    return {
        "rfq_id": case["rfq_id"],
        "status": status,
        "c1": c1,
        "c2": c2,
        "c3": c3,
        "c4": c4,
        "c5": c5,
        "pass": passed,
        "retrieved_ids": [row.get("item_id") or row.get("sku") for row in retrieved],
        "output": output,
    }

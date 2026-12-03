"""Validate LLM draft JSON against live BC rows. Fail closed on mismatch."""

from __future__ import annotations

ALLOWED_STATUS = {"draft", "draft_with_exceptions", "refuse"}


def validate_draft(output: dict, retrieved: list[dict]) -> tuple[bool, str]:
    if not isinstance(output, dict):
        return False, "not_an_object"
    if output.get("status") not in ALLOWED_STATUS:
        return False, "invalid_status"
    if "exceptions" not in output or "lines" not in output:
        return False, "missing_fields"
    catalog = {str(row.get("item_id") or row.get("sku")): row for row in retrieved}
    for line in output.get("lines") or []:
        item_id = str(line.get("item_id") or "")
        if item_id not in catalog:
            return False, "invented_item"
        item = catalog[item_id]
        try:
            catalog_price = float(item.get("unit_price") or item.get("list_price") or item.get("list_price_eur") or 0)
            line_price = float(line.get("unit_price") if line.get("unit_price") is not None else line.get("price_eur", -1))
            if abs(line_price - catalog_price) > 0.01:
                return False, "price_mismatch"
            if int(line.get("stock_qty", -1)) != int(item.get("stock_qty") or 0):
                return False, "stock_mismatch"
        except (TypeError, ValueError):
            return False, "numeric_invalid"
        currency = line.get("currency_code")
        if currency and item.get("currency_code") and str(currency).upper() != str(item.get("currency_code")).upper():
            return False, "currency_mismatch"
    return True, "ok"

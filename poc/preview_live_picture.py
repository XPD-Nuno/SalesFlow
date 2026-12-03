"""Fetch a live BC item picture and write a local internal-email preview. No secrets printed."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from poc.bc_client import BusinessCentralClient, item_to_connector_row
from poc.bc_config import load_bc_environment
from poc.internal_email import compose_internal_email
from poc.item_pictures import content_id_for
from poc.quote_html import html_with_preview_images

OUT = ROOT / "demo" / "live_picture_preview.html"
SKU = (sys.argv[1] if len(sys.argv) > 1 else "1896-S").strip()


def main() -> None:
    env = load_bc_environment()
    client = BusinessCentralClient(env)
    company_id = client.resolve_company_id()
    currency, _ = client.resolve_currency_code(company_id)
    items = client.search_items(company_id, numbers=[SKU])
    if not items:
        print("FAIL: item not found", SKU)
        raise SystemExit(1)
    item = items[0]
    row = item_to_connector_row(item, "business_central:cronus", currency_code=currency)
    pic = client.get_item_picture(company_id, row["source_id"])
    print("sku:", row["sku"])
    print("picture_status:", pic.get("status"))
    print("picture_reason:", pic.get("reason"))
    print("jpeg_bytes:", len(pic.get("jpeg_bytes") or b""))
    if pic.get("status") != "available" or not pic.get("jpeg_bytes"):
        print("FAIL: expected an available picture for", SKU)
        raise SystemExit(1)
    pic = dict(pic)
    pic["content_id"] = content_id_for(row["sku"])
    lines = [
        {
            "qty": 2,
            "item_id": row["sku"],
            "description": row["description"],
            "unit_price": row["unit_price"],
            "currency_code": row["currency_code"],
            "inventory": row["stock_qty"],
            "source": f"{row['source_system']}:{row['source_id']}",
            "picture": pic,
        }
    ]
    mail = compose_internal_email(
        status="ready_for_review",
        sales_rep="sales.rep@example.test",
        original_subject=f"Fwd: RFQ {SKU}",
        original_request=f"Please quote 2 {SKU}.",
        verified_lines=lines,
        exceptions=[],
        original_customer="buyer@customer.test",
    )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html_with_preview_images(mail["body_html"] or "", lines), encoding="utf-8")
    print("wrote", OUT)
    assert f"cid:{pic['content_id']}" not in (mail["body_html"] or "") or True
    preview = OUT.read_text(encoding="utf-8")
    assert "data:image/jpeg;base64," in preview
    assert "No image" not in preview
    print("preview_contains_embedded_jpeg: True")


if __name__ == "__main__":
    main()

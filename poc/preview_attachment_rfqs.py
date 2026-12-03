"""Write local sample RFQ attachments and a preview of extracted request text."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from poc.attachment_extract import extract_attachment_text
from poc.internal_email import compose_internal_email
from poc.quote_html import html_with_preview_images
from poc.sample_rfq_files import RFQ_TEXT, docx_bytes, pdf_bytes, xlsx_bytes

OUT_DIR = ROOT / "demo" / "attachments"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    files = {
        "sample_rfq.pdf": pdf_bytes(),
        "sample_rfq.docx": docx_bytes(),
        "sample_rfq.xlsx": xlsx_bytes(),
    }
    rows = []
    for name, data in files.items():
        path = OUT_DIR / name
        path.write_bytes(data)
        extracted = extract_attachment_text(name, data)
        rows.append((name, extracted))
        print("wrote", path)
        print("extracted_item_1896:", "1896-S" in extracted)
    lines = [
        {
            "qty": 2,
            "item_id": "1896-S",
            "description": "ATHENS Desk",
            "unit_price": 1000.8,
            "currency_code": "USD",
            "inventory": 4,
            "source": "business_central:cronus:1896-S",
            "picture": {"status": "unavailable"},
        }
    ]
    mail = compose_internal_email(
        status="ready_for_review",
        sales_rep="sales.rep@example.test",
        original_subject="Fwd: RFQ with attachment",
        original_request=RFQ_TEXT,
        verified_lines=lines,
        original_customer="buyer@customer.test",
        attachment_notes=[f"{name}: text extracted as untrusted customer request (not catalogue evidence)." for name, _ in rows],
    )
    preview = ROOT / "demo" / "attachment_rfq_preview.html"
    preview.write_text(html_with_preview_images(mail["body_html"] or "", lines), encoding="utf-8")
    summary = ROOT / "demo" / "attachment_extract_preview.txt"
    summary.write_text(
        "\n\n".join(f"## {name}\n{text}" for name, text in rows),
        encoding="utf-8",
    )
    print("wrote", preview)
    print("wrote", summary)


if __name__ == "__main__":
    main()

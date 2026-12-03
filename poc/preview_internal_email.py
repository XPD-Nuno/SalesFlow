"""Write a local HTML preview of the redesigned internal review email. Synthetic data only."""

from __future__ import annotations

import io
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PIL import Image

from poc.internal_email import compose_internal_email
from poc.quote_html import html_with_preview_images

OUT = ROOT / "demo" / "internal_email_preview.html"


def _jpeg(colour: tuple[int, int, int]) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (96, 96), colour).save(buf, format="JPEG", quality=80)
    return buf.getvalue()


def main() -> None:
    lines = [
        {
            "qty": 2,
            "item_id": "1896-S",
            "description": "ATHENS Desk",
            "unit_price": 1000.8,
            "currency_code": "USD",
            "inventory": 510,
            "source": "business_central:cronus:1896-S",
            "picture": {
                "status": "available",
                "jpeg_bytes": _jpeg((27, 58, 75)),
                "content_id": "qg-pic-1896-S",
            },
        },
        {
            "qty": 2,
            "item_id": "1906-S",
            "description": "ATHENS Mobile Pedestal",
            "unit_price": 433.6,
            "currency_code": "USD",
            "inventory": 508,
            "source": "business_central:cronus:1906-S",
            "picture": {"status": "unavailable", "jpeg_bytes": None},
        },
    ]
    mail = compose_internal_email(
        status="ready_for_review",
        sales_rep="sales.rep@example.test",
        original_subject="Fwd: RFQ ATHENS desks",
        original_request="Please quote 2 ATHENS desks (1896-S) and 2 pedestals (1906-S).",
        verified_lines=lines,
        exceptions=["The delivery date is not proved by the Item API."],
        original_customer="buyer@customer.test",
    )
    html = html_with_preview_images(mail["body_html"] or "", lines)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    print("wrote", OUT)


if __name__ == "__main__":
    main()

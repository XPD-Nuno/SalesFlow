"""Local HTML preview of a Graph-style flattened forwarded RFQ. Synthetic data only."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from poc.attachments import inspect_attachments
from poc.graph_mail import _text_body
from poc.internal_email import compose_internal_email
from poc.quote_html import html_with_preview_images
from poc.request_view import build_request_view
from poc.sample_rfq_files import pdf_bytes

OUT = ROOT / "demo" / "forwarded_request_preview.html"

GRAPH_HTML = """
<html><head><meta http-equiv="Content-Type" content="text/html; charset=utf-8"></head>
<body>
<div>Please quote this customer RFQ. The item list is in the PDF.</div>
<div><br></div>
<div>From: Alex Buyer &lt;buyer@customer.test&gt;<br>
Sent: Tuesday, 30 September 2026 10:12<br>
To: Sales Rep &lt;sales.rep@example.test&gt;<br>
Subject: RFQ &mdash; ATHENS desks for Q4</div>
<div><br></div>
<div>Could you send pricing&nbsp;and availability for the attached list?</div>
</body></html>
"""


def main() -> None:
    body = _text_body({"contentType": "HTML", "content": GRAPH_HTML})
    pdf = pdf_bytes("Please quote 2 ATHENS desks (1896-S) and 2 pedestals (1906-S).")
    attach = inspect_attachments(
        [{"filename": "Q4-ATHENS-RFQ.pdf", "content_bytes": pdf, "size": len(pdf)}]
    )
    view = build_request_view(
        subject="Fwd: RFQ — ATHENS desks for Q4",
        body=body,
        attachment_text=attach.get("text") or "",
        requested_lines=[
            {"item_number": "1896-S", "quantity": 2},
            {"item_number": "1906-S", "quantity": 2},
        ],
        original_customer="buyer@customer.test",
    )
    lines = [
        {
            "qty": 2,
            "item_id": "1896-S",
            "description": "ATHENS Desk",
            "unit_price": 1000.8,
            "currency_code": "USD",
            "inventory": 510,
            "source": "business_central:cronus:1896-S",
            "picture": {"status": "unavailable"},
        },
        {
            "qty": 2,
            "item_id": "1906-S",
            "description": "ATHENS Mobile Pedestal",
            "unit_price": 433.6,
            "currency_code": "USD",
            "inventory": 508,
            "source": "business_central:cronus:1906-S",
            "picture": {"status": "unavailable"},
        },
    ]
    mail = compose_internal_email(
        status="ready_for_review",
        sales_rep="sales.rep@example.test",
        original_subject="Fwd: RFQ — ATHENS desks for Q4",
        original_request=body,
        verified_lines=lines,
        exceptions=[],
        original_customer="buyer@customer.test",
        attachment_notes=attach.get("notes") or [],
        request_view=view,
    )
    html = html_with_preview_images(mail["body_html"] or "", lines)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    print("wrote", OUT)
    print("from:", view.get("from"))
    print("sent:", view.get("sent"))
    print("subject:", view.get("original_subject"))
    print("sales_note:", view.get("sales_note"))
    print("message:", view.get("email_message"))
    assert "Sent:" not in (view.get("from") or "")
    assert "&lt;" not in (view.get("from") or "")
    assert "&amp;lt;" not in html
    assert "Alex Buyer" in html


if __name__ == "__main__":
    main()

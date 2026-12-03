"""Presentation of forwarded RFQs in the internal review email. Synthetic data only."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from poc.internal_email import compose_internal_email
from poc.request_view import build_request_view, split_forwarded_body
from poc.sample_rfq_files import pdf_bytes

SALES = "sales.rep@example.test"
CUSTOMER = "buyer@customer.test"

OUTLOOK_FORWARD = """Please quote this customer RFQ. The item list is in the PDF.

From: Alex Buyer <buyer@customer.test>
Sent: Tuesday, 30 September 2026 10:12
To: Sales Rep <sales.rep@example.test>
Subject: RFQ — ATHENS desks for Q4

Could you send pricing and availability for the attached list?
"""

ATTACHMENT_TEXT = (
    "[attachment:Q4-ATHENS-RFQ.pdf]\n"
    "Please quote 2 ATHENS desks (1896-S) and 2 pedestals (1906-S).\n"
)


def test_outlook_forward_splits_note_headers_and_message():
    note, headers, original = split_forwarded_body(OUTLOOK_FORWARD)
    assert "item list is in the PDF" in note
    assert "buyer@customer.test" in headers["from"]
    assert "30 September 2026" in headers["sent"]
    assert "ATHENS desks for Q4" in headers["subject"]
    assert "pricing and availability" in original
    assert "From:" not in original
    assert "Please quote this customer" not in original


def test_original_message_banner_still_splits():
    body = (
        "FYI — please process.\n\n"
        "-----Original Message-----\n"
        "From: buyer@customer.test\n"
        "Sent: 1 Oct 2026\n"
        "Subject: desks\n\n"
        "Please quote 1896-S.\n"
    )
    note, headers, original = split_forwarded_body(body)
    assert note.startswith("FYI")
    assert headers["from"] == "buyer@customer.test"
    assert "Please quote 1896-S" in original


GRAPH_HTML_FORWARD = """
<html><body>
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

GRAPH_FLAT_FORWARD = (
    "Please quote this customer RFQ. The item list is in the PDF. "
    "From: Alex Buyer &lt;buyer@customer.test&gt; "
    "Sent: Tuesday, 30 September 2026 10:12 "
    "To: Sales Rep &lt;sales.rep@example.test&gt; "
    "Subject: RFQ — ATHENS desks for Q4 "
    "Could you send pricing&nbsp;and availability for the attached list?"
)


def test_graph_html_forward_splits_cleanly():
    from poc.graph_mail import _text_body

    body = _text_body({"contentType": "HTML", "content": GRAPH_HTML_FORWARD})
    note, headers, original = split_forwarded_body(body)
    assert "item list is in the PDF" in note
    assert headers["from"] == "Alex Buyer <buyer@customer.test>"
    assert "Sent:" not in headers["from"]
    assert "30 September 2026" in headers["sent"]
    assert "ATHENS desks for Q4" in headers["subject"]
    assert "pricing and availability" in original
    assert "&lt;" not in headers["from"]
    assert "&nbsp;" not in original


def test_flattened_graph_body_does_not_dump_into_from():
    view = build_request_view(
        subject="Fwd: RFQ — ATHENS desks for Q4",
        body=GRAPH_FLAT_FORWARD,
        attachment_text=ATTACHMENT_TEXT,
        requested_lines=[{"item_number": "1896-S", "quantity": 2}],
        original_customer=CUSTOMER,
    )
    assert view["from"] == "Alex Buyer <buyer@customer.test>"
    assert "Sent:" not in view["from"]
    assert "Subject:" not in view["from"]
    assert "30 September 2026" in view["sent"]
    assert "attached list" in view["email_message"]
    assert "&lt;" not in view["from"]
    assert "&nbsp;" not in (view["email_message"] or "")


def test_request_view_keeps_attachment_source_and_skips_raw_dump():
    view = build_request_view(
        subject="Fwd: RFQ — ATHENS desks for Q4",
        body=OUTLOOK_FORWARD,
        attachment_text=ATTACHMENT_TEXT,
        requested_lines=[
            {"item_number": "1896-S", "quantity": 2},
            {"item_number": "1906-S", "quantity": 2},
        ],
        original_customer=CUSTOMER,
    )
    assert "Alex Buyer" in view["from"]
    assert view["sales_note"].startswith("Please quote this customer")
    assert "attached list" in view["email_message"]
    assert "[attachment:" not in (view["email_message"] or "")
    assert "1896-S" not in (view["email_message"] or "")
    sources = {row["item"]: row["source"] for row in view["extracted_lines"]}
    assert sources["1896-S"] == "Attachment: Q4-ATHENS-RFQ.pdf"
    assert sources["1906-S"] == "Attachment: Q4-ATHENS-RFQ.pdf"
    assert view["extracted_lines"][0]["qty"] == 2


def test_internal_html_presents_forwarded_pdf_without_dense_blob():
    view = build_request_view(
        subject="Fwd: RFQ — ATHENS desks for Q4",
        body=OUTLOOK_FORWARD,
        attachment_text=ATTACHMENT_TEXT,
        requested_lines=[
            {"item_number": "1896-S", "quantity": 2},
            {"item_number": "1906-S", "quantity": 2},
        ],
        original_customer=CUSTOMER,
    )
    mail = compose_internal_email(
        status="ready_for_review",
        sales_rep=SALES,
        original_subject="Fwd: RFQ — ATHENS desks for Q4",
        original_request=OUTLOOK_FORWARD + "\n" + ATTACHMENT_TEXT,
        verified_lines=[
            {
                "qty": 2,
                "item_id": "1896-S",
                "description": "ATHENS Desk",
                "unit_price": 1000.8,
                "currency_code": "USD",
                "inventory": 4,
                "source": "business_central:id-1896-S",
                "picture": {"status": "unavailable"},
            },
            {
                "qty": 2,
                "item_id": "1906-S",
                "description": "ATHENS Mobile Pedestal",
                "unit_price": 433.6,
                "currency_code": "USD",
                "inventory": 12,
                "source": "business_central:id-1906-S",
                "picture": {"status": "unavailable"},
            },
        ],
        original_customer=CUSTOMER,
        attachment_notes=[
            "Q4-ATHENS-RFQ.pdf: text extracted as untrusted customer request (not catalogue evidence)."
        ],
        request_view=view,
    )
    html = mail["body_html"]
    text = mail["body"]
    assert "-----Original Message-----" not in html
    assert "[attachment:" not in html
    assert "Q4-ATHENS-RFQ.pdf: text extracted" in html
    assert html.count("Attachment: Q4-ATHENS-RFQ.pdf") == 2
    assert "Sales note" in html
    assert "item list is in the PDF" in html
    assert "Alex Buyer" in html
    assert CUSTOMER in html
    assert "&amp;lt;" not in html
    assert "&amp;nbsp;" not in html
    assert "Sent:" not in view["from"]
    assert "Subject:" not in view["from"]
    assert CUSTOMER not in mail["to"] + mail["cc"] + mail["bcc"]
    assert "1896-S" in html
    assert "1906-S" in html
    assert "qty 2" in html
    assert "Attachment: Q4-ATHENS-RFQ.pdf" in html
    assert "not sent to the customer" in html.lower()
    assert "A person must send any customer reply" in html
    assert mail["send_to_customer"] is False
    assert "Suggested customer reply" in html
    assert "Your requested quotation" in html
    assert CUSTOMER not in mail["customer_draft"]
    assert "Request summary" in text
    assert "Sales note:" in text
    pdf = pdf_bytes()
    assert pdf.startswith(b"%PDF")

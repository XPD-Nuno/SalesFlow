"""HTML quotation table: escaping, layout, no customer recipients."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from poc.internal_email import compose_internal_email
from poc.quote_html import customer_quotation_html

SALES = "sales.rep@example.test"
CUSTOMER = "buyer@customer.test"


def test_customer_html_escapes_and_fallback():
    html = customer_quotation_html(
        customer_name="there",
        lines=[
            {
                "item_id": "1896-S",
                "description": 'ATHENS Desk <script>alert(1)</script>',
                "qty": 2,
                "unit_price": 1000.8,
                "currency_code": "USD",
                "inventory": 510,
                "picture": {"status": "unavailable"},
            },
            {
                "item_id": "1906-S",
                "description": "ATHENS Mobile Pedestal",
                "qty": 2,
                "unit_price": 433.6,
                "currency_code": "USD",
                "inventory": 508,
                "picture": {
                    "status": "available",
                    "jpeg_bytes": b"x",
                    "content_id": "qg-pic-1906-S",
                },
            },
        ],
    )
    assert "Your requested quotation" in html
    assert "&lt;script&gt;" in html
    assert "<script>" not in html
    assert "No image" in html
    assert "cid:qg-pic-1906-S" in html
    assert "USD 1,000.80" in html
    assert CUSTOMER not in html
    assert "Bearer" not in html


def test_internal_html_omits_empty_notes_and_keeps_facts():
    mail = compose_internal_email(
        status="ready_for_review",
        sales_rep=SALES,
        original_subject="Fwd: RFQ",
        original_request="Please quote 1896-S",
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
            }
        ],
        exceptions=["None recorded.", "  "],
        original_customer=CUSTOMER,
    )
    html = mail["body_html"]
    assert "Needs attention" not in html
    assert "<ul></ul>" not in html
    assert "1896-S" in html
    assert "USD 1,000.80" in html
    assert "2" in html
    assert ">4<" in html or "4</td>" in html
    assert "business_central:id-1896-S" in html
    assert "Live BC source:" in html
    assert "Not from the email, attachment, picture, or language model" in html
    assert "not sent to the customer" in html.lower()
    assert "visual context only" in html.lower()
    assert mail["send_to_customer"] is False
    assert mail["create_bc_sales_quote"] is False
    assert mail["to"] == [SALES]
    assert mail["cc"] == [] and mail["bcc"] == []
    assert CUSTOMER in html
    assert CUSTOMER not in mail["to"] + mail["cc"] + mail["bcc"]
    assert CUSTOMER not in (mail.get("customer_draft") or "")


def test_internal_compose_never_addresses_customer():
    mail = compose_internal_email(
        status="ready_for_review",
        sales_rep=SALES,
        original_subject="Fwd: RFQ",
        original_request="Please quote 1896-S",
        verified_lines=[
            {
                "qty": 2,
                "item_id": "1896-S",
                "description": "ATHENS Desk",
                "unit_price": 1000.8,
                "currency_code": "USD",
                "inventory": 4,
                "source": "business_central:id",
                "picture": {"status": "unavailable"},
            }
        ],
        original_customer=CUSTOMER,
    )
    assert mail["to"] == [SALES]
    assert mail["cc"] == [] and mail["bcc"] == []
    assert CUSTOMER not in mail["to"] + mail["cc"] + mail["bcc"]
    assert "draft for sales review" in mail["body_html"].lower()
    assert mail["customer_draft_included"] is True

"""PDF, Word and Excel attachment extraction. Synthetic files only."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from poc.attachment_extract import AttachmentExtractError, extract_attachment_text
from poc.attachments import inspect_attachments
from poc.intake import IncomingMessage
from poc.pipeline import process_message
from poc.sample_rfq_files import docx_bytes, encrypted_pdf_bytes, pdf_bytes, xlsx_bytes

SALES = "sales.rep@example.test"


@pytest.fixture(autouse=True)
def _static_auth(monkeypatch):
    monkeypatch.setenv("QUOTEGROUND_AUTH_MODE", "static")
    monkeypatch.setenv("QUOTEGROUND_APPROVED_SENDERS", SALES)
    monkeypatch.setenv("QUOTEGROUND_INTERNAL_DOMAINS", "example.test")


def _bc(numbers):
    rows = []
    for sku in numbers:
        rows.append(
            {
                "item_id": sku,
                "sku": sku,
                "description": f"Item {sku}",
                "unit_price": 100.0,
                "list_price": 100.0,
                "currency_code": "USD",
                "stock_qty": 4,
                "source_system": "business_central:cronus",
                "source_id": f"id-{sku}",
            }
        )
    return rows, "live_bc"


def _draft(_rfq, retrieved):
    return {
        "status": "draft",
        "exceptions": [],
        "lines": [
            {
                "item_id": row["sku"],
                "qty": 2,
                "unit_price": row["unit_price"],
                "currency_code": "USD",
                "stock_qty": row["stock_qty"],
                "lead_time_days": None,
                "source": f"{row['source_system']}:{row['source_id']}",
            }
            for row in retrieved
        ],
    }


def test_extract_pdf_docx_xlsx_item_numbers():
    assert "1896-S" in extract_attachment_text("rfq.pdf", pdf_bytes())
    assert "1896-S" in extract_attachment_text("rfq.docx", docx_bytes())
    xlsx_text = extract_attachment_text("rfq.xlsx", xlsx_bytes(include_formula=True))
    assert "1896-S" in xlsx_text
    assert "1906-S" in xlsx_text
    assert "=B3*10" in xlsx_text


def test_encrypted_pdf_requires_review():
    with pytest.raises(AttachmentExtractError) as exc:
        extract_attachment_text("secret.pdf", encrypted_pdf_bytes())
    assert exc.value.reason == "encrypted"


def test_corrupt_pdf_requires_review():
    result = inspect_attachments([{"filename": "broken.pdf", "content_bytes": b"%PDF-1.4 junk", "size": 14}])
    assert result["ok"] is False
    assert result["reason"] in {"unreadable", "no_extractable_text"}


def test_macro_office_rejected():
    result = inspect_attachments([{"filename": "rfq.docm", "text": "1896-S", "size": 8}])
    assert result["ok"] is False
    assert result["reason"] == "unsupported_or_unsafe_type"
    result_xls = inspect_attachments([{"filename": "rfq.xlsm", "text": "1896-S", "size": 8}])
    assert result_xls["ok"] is False


def test_pipeline_reads_pdf_attachment(monkeypatch):
    pdf = pdf_bytes()
    message = IncomingMessage(
        authenticated_sender=SALES,
        subject="Fwd: RFQ",
        body="Please quote the attached list.",
        mailbox_message_id="att-pdf",
        attachments=[{"filename": "customer-rfq.pdf", "content_bytes": pdf, "size": len(pdf)}],
    )
    result = process_message(message, bc_lookup=_bc, drafter=_draft)
    assert result["status"] == "ready_for_review"
    assert {r["sku"] for r in result["retrieved"]} == {"1896-S", "1906-S"}
    html = result["internal_email"]["body_html"]
    assert "customer-rfq.pdf" in html
    assert "untrusted customer request" in html.lower()
    assert result["send_to_customer"] is False


def test_pipeline_reads_docx_and_xlsx():
    word = docx_bytes()
    sheet = xlsx_bytes()
    for name, data in (("rfq.docx", word), ("rfq.xlsx", sheet)):
        message = IncomingMessage(
            authenticated_sender=SALES,
            subject="Fwd",
            body="Please quote as attached.",
            mailbox_message_id=f"att-{name}",
            attachments=[{"filename": name, "content_bytes": data, "size": len(data)}],
        )
        result = process_message(message, bc_lookup=_bc, drafter=_draft)
        assert result["status"] == "ready_for_review", name
        assert "1896-S" in {r["sku"] for r in result["retrieved"]}

"""Build tiny synthetic RFQ documents for tests and local preview. No real customer data."""

from __future__ import annotations

import io

RFQ_TEXT = "Please quote 2 ATHENS desks (1896-S) and 2 pedestals (1906-S)."


def pdf_bytes(text: str = RFQ_TEXT) -> bytes:
    from fpdf import FPDF

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=12)
    pdf.multi_cell(0, 8, text)
    return bytes(pdf.output())


def encrypted_pdf_bytes(text: str = RFQ_TEXT, password: str = "secret") -> bytes:
    from pypdf import PdfReader, PdfWriter

    writer = PdfWriter()
    writer.append(io.BytesIO(pdf_bytes(text)))
    writer.encrypt(password)
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def docx_bytes(text: str = RFQ_TEXT) -> bytes:
    from docx import Document

    document = Document()
    document.add_paragraph(text)
    table = document.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = "1896-S"
    table.rows[0].cells[1].text = "2"
    out = io.BytesIO()
    document.save(out)
    return out.getvalue()


def xlsx_bytes(include_formula: bool = False) -> bytes:
    from openpyxl import Workbook

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "RFQ"
    sheet["A1"] = "Please quote"
    sheet["A2"] = "Item"
    sheet["B2"] = "Qty"
    sheet["A3"] = "1896-S"
    sheet["B3"] = 2
    sheet["A4"] = "1906-S"
    sheet["B4"] = 2
    if include_formula:
        sheet["C3"] = "=B3*10"
    out = io.BytesIO()
    workbook.save(out)
    return out.getvalue()

"""Extract untrusted customer-request text from attachments. Never executes macros or formulas."""

from __future__ import annotations

import io
import zipfile

from poc.policy import ALLOWED_ATTACHMENT_SUFFIXES, DENIED_ATTACHMENT_SUFFIXES


class AttachmentExtractError(ValueError):
    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


def _zip_names(data: bytes) -> list[str]:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            return zf.namelist()
    except zipfile.BadZipFile as exc:
        raise AttachmentExtractError("unreadable") from exc


def _reject_macros(data: bytes) -> None:
    names = [n.lower() for n in _zip_names(data)]
    if any("vbaproject.bin" in n or n.endswith(".bin") and "vba" in n for n in names):
        raise AttachmentExtractError("macros_not_allowed")


def extract_plain(data: bytes) -> str:
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        try:
            return data.decode("cp1252")
        except UnicodeDecodeError as exc:
            raise AttachmentExtractError("not_plain_text") from exc


def extract_pdf(data: bytes) -> str:
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError

    try:
        reader = PdfReader(io.BytesIO(data))
    except (PdfReadError, Exception) as exc:
        raise AttachmentExtractError("unreadable") from exc
    if getattr(reader, "is_encrypted", False):
        raise AttachmentExtractError("encrypted")
    pages = []
    for page in list(reader.pages)[:20]:
        try:
            pages.append(page.extract_text() or "")
        except Exception as exc:
            raise AttachmentExtractError("unreadable") from exc
    text = "\n".join(pages).strip()
    if not text:
        raise AttachmentExtractError("no_extractable_text")
    return text


def extract_docx(data: bytes) -> str:
    from docx import Document
    from docx.opc.exceptions import PackageNotFoundError

    _reject_macros(data)
    try:
        document = Document(io.BytesIO(data))
    except (PackageNotFoundError, ValueError, KeyError) as exc:
        raise AttachmentExtractError("unreadable") from exc
    chunks: list[str] = []
    for para in document.paragraphs:
        if para.text.strip():
            chunks.append(para.text)
    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                chunks.append(" | ".join(cells))
    text = "\n".join(chunks).strip()
    if not text:
        raise AttachmentExtractError("no_extractable_text")
    return text


def extract_xlsx(data: bytes) -> str:
    from openpyxl import load_workbook

    _reject_macros(data)
    try:
        workbook = load_workbook(io.BytesIO(data), read_only=True, data_only=False)
    except Exception as exc:
        raise AttachmentExtractError("unreadable") from exc
    chunks: list[str] = []
    try:
        for sheet in workbook.worksheets[:8]:
            chunks.append(f"[sheet:{sheet.title}]")
            for row in sheet.iter_rows(max_row=200, max_col=24, values_only=True):
                cells = []
                for value in row:
                    if value is None:
                        continue
                    cells.append(str(value))
                if cells:
                    chunks.append(" | ".join(cells))
    finally:
        workbook.close()
    body_lines = [line for line in chunks if not line.startswith("[sheet:")]
    if not body_lines:
        raise AttachmentExtractError("no_extractable_text")
    return "\n".join(chunks).strip()


def extract_attachment_text(filename: str, data: bytes) -> str:
    suffix = ""
    lower = (filename or "").lower()
    if "." in lower:
        suffix = "." + lower.rsplit(".", 1)[-1]
    if suffix in DENIED_ATTACHMENT_SUFFIXES or suffix not in ALLOWED_ATTACHMENT_SUFFIXES:
        raise AttachmentExtractError("unsupported_or_unsafe_type")
    if suffix in {".txt", ".csv", ".md"}:
        return extract_plain(data)
    if suffix == ".pdf":
        return extract_pdf(data)
    if suffix == ".docx":
        return extract_docx(data)
    if suffix == ".xlsx":
        return extract_xlsx(data)
    raise AttachmentExtractError("unsupported_or_unsafe_type")

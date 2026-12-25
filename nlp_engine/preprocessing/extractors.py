"""Multi-format document validation and text/metadata extraction (PDF, DOCX, TXT, CSV, XLSX)."""

from __future__ import annotations

import csv
import io
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from docx import Document as DocxDocument
from openpyxl import load_workbook
from pypdf import PdfReader

SUPPORTED_EXTENSIONS: dict[str, str] = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".txt": "text/plain",
    ".csv": "text/csv",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}

MAX_ZIP_EXPANSION_BYTES = 100 * 1024 * 1024  # 100 MB decompression guard against zip bombs.
MAX_EXTRACTED_CHARS = 2_000_000
MAX_SPREADSHEET_ROWS = 10_000


class DocumentValidationError(ValueError):
    """Raised when an uploaded document fails format, integrity, or security checks."""


@dataclass
class ExtractedSection:
    """Logical section extracted from a document (page, sheet, or body)."""

    text: str
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class ExtractionResult:
    """Structured extraction output containing sections and document-level metadata."""

    sections: list[ExtractedSection]
    metadata: dict[str, Any]


def validate_upload_bytes(filename: str, content: bytes, max_size_bytes: int) -> str:
    """Validate extension, size, magic signature, and basic malicious payload guards.

    Returns the normalized lowercase file extension (e.g. `.pdf`).
    """
    ext = Path(filename).suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        allowed = ", ".join(sorted(SUPPORTED_EXTENSIONS.keys()))
        raise DocumentValidationError(f"Unsupported file format '{ext}'. Allowed: {allowed}")

    if not content:
        raise DocumentValidationError("Uploaded file is empty.")
    if len(content) > max_size_bytes:
        limit_mb = max_size_bytes // (1024 * 1024)
        raise DocumentValidationError(f"File exceeds maximum allowed size of {limit_mb} MB.")

    if ext == ".pdf" and not content.startswith(b"%PDF"):
        raise DocumentValidationError("File signature does not match a valid PDF document.")

    if ext in (".docx", ".xlsx"):
        if not content.startswith(b"PK\x03\x04"):
            raise DocumentValidationError(f"File signature does not match a valid {ext.upper()} archive.")
        _validate_office_zip_safety(content)

    if ext in (".txt", ".csv") and b"\x00" in content[:4096]:
        raise DocumentValidationError("Binary null bytes detected in text/CSV file.")

    return ext


def _validate_office_zip_safety(content: bytes) -> None:
    """Guard OOXML archives against zip bombs and embedded macro binaries."""
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            total_uncompressed = 0
            for info in archive.infolist():
                name_lower = info.filename.lower()
                if ".." in name_lower or name_lower.startswith("/"):
                    raise DocumentValidationError("Unsafe path entry detected inside archive.")
                if name_lower.endswith("vbaproject.bin"):
                    raise DocumentValidationError("Macro-enabled Office files are not permitted.")
                total_uncompressed += info.file_size
                if total_uncompressed > MAX_ZIP_EXPANSION_BYTES:
                    raise DocumentValidationError("Archive uncompressed size exceeds safety limit.")
    except zipfile.BadZipFile as exc:
        raise DocumentValidationError("Corrupted OOXML archive.") from exc


def extract_document_content(file_path: Path) -> ExtractionResult:
    """Extract text sections and metadata from a validated file on disk."""
    ext = file_path.suffix.lower()
    if ext == ".pdf":
        return _extract_pdf(file_path)
    if ext == ".docx":
        return _extract_docx(file_path)
    if ext == ".txt":
        return _extract_txt(file_path)
    if ext == ".csv":
        return _extract_csv(file_path)
    if ext == ".xlsx":
        return _extract_xlsx(file_path)
    raise DocumentValidationError(f"Unsupported extension: {ext}")


def _extract_pdf(file_path: Path) -> ExtractionResult:
    reader = PdfReader(str(file_path))
    sections: list[ExtractedSection] = []
    total_chars = 0
    for page_num, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        if text.strip():
            total_chars += len(text)
            if total_chars > MAX_EXTRACTED_CHARS:
                break
            sections.append(ExtractedSection(text=text, metadata={"page": page_num}))

    doc_meta: dict[str, Any] = {"page_count": len(reader.pages), "format": "pdf"}
    if reader.metadata:
        for key in ("title", "author", "subject"):
            val = getattr(reader.metadata, key, None)
            if val:
                doc_meta[key] = str(val)[:300]
    return ExtractionResult(sections=sections, metadata=doc_meta)


def _extract_docx(file_path: Path) -> ExtractionResult:
    doc = DocxDocument(str(file_path))
    paragraphs: list[str] = []
    for p in doc.paragraphs:
        if p.text.strip():
            paragraphs.append(p.text.strip())
    for table in doc.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
            if row_text:
                paragraphs.append(row_text)

    combined = "\n".join(paragraphs)[:MAX_EXTRACTED_CHARS]
    sections = [ExtractedSection(text=combined, metadata={"section": "body"})] if combined else []
    meta: dict[str, Any] = {"format": "docx", "paragraph_count": len(paragraphs)}
    if doc.core_properties.title:
        meta["title"] = str(doc.core_properties.title)[:300]
    if doc.core_properties.author:
        meta["author"] = str(doc.core_properties.author)[:300]
    return ExtractionResult(sections=sections, metadata=meta)


def _extract_txt(file_path: Path) -> ExtractionResult:
    raw = file_path.read_bytes()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("latin-1", errors="replace")
    text = text[:MAX_EXTRACTED_CHARS]
    sections = [ExtractedSection(text=text, metadata={"section": "text"})] if text.strip() else []
    return ExtractionResult(sections=sections, metadata={"format": "txt", "char_count": len(text)})


def _extract_csv(file_path: Path) -> ExtractionResult:
    raw = file_path.read_bytes()
    try:
        decoded = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        decoded = raw.decode("latin-1", errors="replace")

    reader = csv.reader(io.StringIO(decoded))
    rows = list(reader)
    if not rows:
        return ExtractionResult(sections=[], metadata={"format": "csv", "row_count": 0})

    headers = [h.strip() for h in rows[0]]
    formatted_lines: list[str] = []
    for idx, row in enumerate(rows[1 : MAX_SPREADSHEET_ROWS + 1], start=1):
        pairs = [
            f"{headers[col] if col < len(headers) and headers[col] else f'col_{col}'}: {val.strip()}"
            for col, val in enumerate(row)
            if val.strip()
        ]
        if pairs:
            formatted_lines.append(f"Row {idx}: " + "; ".join(pairs))

    combined = "\n".join(formatted_lines)[:MAX_EXTRACTED_CHARS]
    sections = [ExtractedSection(text=combined, metadata={"section": "csv"})] if combined else []
    return ExtractionResult(
        sections=sections,
        metadata={"format": "csv", "row_count": max(0, len(rows) - 1), "columns": headers},
    )


def _extract_xlsx(file_path: Path) -> ExtractionResult:
    workbook = load_workbook(filename=str(file_path), read_only=True, data_only=True)
    sections: list[ExtractedSection] = []
    total_chars = 0
    try:
        for sheet_name in workbook.sheetnames:
            sheet = workbook[sheet_name]
            rows_iter = sheet.iter_rows(values_only=True)
            header_row = next(rows_iter, None)
            if not header_row:
                continue
            headers = [str(h).strip() if h is not None else f"col_{i}" for i, h in enumerate(header_row)]
            lines: list[str] = []
            for idx, row in enumerate(rows_iter, start=1):
                if idx > MAX_SPREADSHEET_ROWS:
                    break
                pairs = [
                    f"{headers[col] if col < len(headers) else f'col_{col}'}: {str(val).strip()}"
                    for col, val in enumerate(row)
                    if val is not None and str(val).strip()
                ]
                if pairs:
                    lines.append(f"Row {idx}: " + "; ".join(pairs))

            if lines:
                sheet_text = f"Sheet: {sheet_name}\n" + "\n".join(lines)
                total_chars += len(sheet_text)
                if total_chars > MAX_EXTRACTED_CHARS:
                    break
                sections.append(ExtractedSection(text=sheet_text, metadata={"sheet": sheet_name}))

        return ExtractionResult(
            sections=sections,
            metadata={"format": "xlsx", "sheet_names": list(workbook.sheetnames)},
        )
    finally:
        workbook.close()

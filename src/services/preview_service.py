from pathlib import Path

from docx import Document
from openpyxl import load_workbook

from src.services.file_service import absolute_from_relative


def build_file_preview(relative_path):
    abs_path = absolute_from_relative(relative_path)
    extension = abs_path.suffix.lower()

    if extension == ".docx":
        return preview_docx(abs_path)
    if extension == ".xlsx":
        return preview_xlsx(abs_path)

    return {
        "type": "unsupported",
        "message": "Preview is available for .docx and .xlsx files. Download to view full content.",
    }


def preview_docx(path: Path):
    doc = Document(path)
    lines = [paragraph.text.strip() for paragraph in doc.paragraphs if paragraph.text.strip()]

    if not lines:
        lines = ["No readable paragraph text found in this document."]

    return {
        "type": "docx",
        "lines": lines[:80],
    }


def preview_xlsx(path: Path):
    workbook = load_workbook(path, data_only=True)
    sheet = workbook.active

    rows = []
    for row in sheet.iter_rows(min_row=1, max_row=60, values_only=True):
        rows.append(["" if cell is None else str(cell) for cell in row])

    if not rows:
        rows = [["No data found in worksheet."]]

    return {
        "type": "xlsx",
        "sheet_name": sheet.title,
        "rows": rows,
    }

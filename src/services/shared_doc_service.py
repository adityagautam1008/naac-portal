"""Service for shared live-editable documents (Excel → Browser → Excel)."""

import io
from datetime import datetime, timezone

from bson import ObjectId
from openpyxl import Workbook, load_workbook
from pymongo import ASCENDING, DESCENDING


def ensure_shared_doc_indexes(db):
    db.shared_documents.create_index([("created_at", DESCENDING)])
    db.shared_documents.create_index([("assigned_faculty_ids", ASCENDING)])


def parse_excel_to_sheets(file_storage):
    """Read an uploaded Excel file and return a list of sheet dicts."""
    wb = load_workbook(file_storage, data_only=True)
    sheets = []

    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        rows = []
        for row in ws.iter_rows(values_only=True):
            cells = [str(cell) if cell is not None else "" for cell in row]
            rows.append(cells)

        if not rows:
            continue

        # First row = headers, rest = data rows
        headers = rows[0] if rows else []
        data_rows = rows[1:] if len(rows) > 1 else []

        sheets.append({
            "name": sheet_name,
            "headers": headers,
            "col_count": len(headers),
            "rows": data_rows,
        })

    wb.close()
    return sheets


def create_shared_document(db, title, original_filename, sheets, faculty_ids, admin_id):
    """Create a new shared document in MongoDB."""
    now = datetime.now(timezone.utc)

    # Build the edit_log-ready rows with metadata
    processed_sheets = []
    for sheet in sheets:
        processed_rows = []
        for row_idx, cells in enumerate(sheet["rows"]):
            # Pad cells to match header count
            padded = cells + [""] * (sheet["col_count"] - len(cells))
            processed_rows.append({
                "row_index": row_idx,
                "cells": padded[:sheet["col_count"]],
            })
        processed_sheets.append({
            "name": sheet["name"],
            "headers": sheet["headers"],
            "col_count": sheet["col_count"],
            "rows": processed_rows,
        })

    document = {
        "title": title,
        "original_filename": original_filename,
        "sheets": processed_sheets,
        "assigned_faculty_ids": [ObjectId(fid) for fid in faculty_ids],
        "created_by": ObjectId(admin_id),
        "created_at": now,
        "updated_at": now,
        "last_edited_by": None,
        "last_edited_by_name": None,
        "is_active": True,
    }
    result = db.shared_documents.insert_one(document)
    return result.inserted_id


def get_shared_doc(db, doc_id):
    """Get a shared document by ID."""
    try:
        oid = ObjectId(doc_id)
    except Exception:
        return None
    return db.shared_documents.find_one({"_id": oid, "is_active": True})


def list_shared_docs_for_admin(db):
    """List all active shared documents for admin."""
    return list(db.shared_documents.find({"is_active": True}).sort("created_at", DESCENDING))


def list_shared_docs_for_faculty(db, faculty_id):
    """List shared docs assigned to a specific faculty member."""
    try:
        oid = ObjectId(faculty_id)
    except Exception:
        return []
    return list(
        db.shared_documents.find(
            {"assigned_faculty_ids": oid, "is_active": True}
        ).sort("created_at", DESCENDING)
    )


def update_cell(db, doc_id, sheet_index, row_index, col_index, value, editor_id, editor_name):
    """Update a single cell value in a shared document."""
    now = datetime.now(timezone.utc)
    try:
        oid = ObjectId(doc_id)
    except Exception:
        return False

    field_path = f"sheets.{sheet_index}.rows.{row_index}.cells.{col_index}"
    result = db.shared_documents.update_one(
        {"_id": oid, "is_active": True},
        {
            "$set": {
                field_path: value,
                "updated_at": now,
                "last_edited_by": ObjectId(editor_id),
                "last_edited_by_name": editor_name,
            }
        },
    )
    return result.modified_count > 0


def add_row(db, doc_id, sheet_index):
    """Add a new empty row to a sheet."""
    doc = get_shared_doc(db, doc_id)
    if not doc:
        return False

    sheet = doc["sheets"][sheet_index]
    col_count = sheet["col_count"]
    new_row = {
        "row_index": len(sheet["rows"]),
        "cells": [""] * col_count,
    }

    result = db.shared_documents.update_one(
        {"_id": doc["_id"]},
        {
            "$push": {f"sheets.{sheet_index}.rows": new_row},
            "$set": {"updated_at": datetime.now(timezone.utc)},
        },
    )
    return result.modified_count > 0


def export_to_excel(doc):
    """Export a shared document back to an Excel file in memory."""
    wb = Workbook()
    # Remove the default sheet
    wb.remove(wb.active)

    for sheet_data in doc.get("sheets", []):
        if not sheet_data or not isinstance(sheet_data, dict):
            continue
        ws = wb.create_sheet(title=sheet_data.get("name", "Sheet"))

        # Write headers
        for col_idx, header in enumerate(sheet_data.get("headers", []), start=1):
            ws.cell(row=1, column=col_idx, value=header)

        # Write data rows
        for row_data in sheet_data.get("rows", []):
            if not isinstance(row_data, dict):
                continue
            row_num = row_data.get("row_index", 0) + 2  # +2 because headers are row 1
            for col_idx, cell_value in enumerate(row_data.get("cells", []), start=1):
                ws.cell(row=row_num, column=col_idx, value=cell_value)

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    wb.close()
    return output


def delete_shared_doc(db, doc_id):
    """Soft-delete a shared document."""
    try:
        oid = ObjectId(doc_id)
    except Exception:
        return False
    result = db.shared_documents.update_one(
        {"_id": oid},
        {"$set": {"is_active": False, "updated_at": datetime.now(timezone.utc)}},
    )
    return result.modified_count > 0

"""JSON API endpoints for shared document auto-save and data polling."""

from flask import Blueprint, g, jsonify, request

from src.db import get_db
from src.decorators import login_required
from src.services.shared_doc_service import add_row, get_shared_doc, update_cell

api_bp = Blueprint("api", __name__, url_prefix="/api")


@api_bp.route("/shared-doc/<doc_id>/save-cell", methods=["POST"])
@login_required()
def save_cell(doc_id):
    """Auto-save a single cell edit."""
    db = get_db()
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"ok": False, "error": "Invalid JSON"}), 400

    sheet_index = data.get("sheet_index")
    row_index = data.get("row_index")
    col_index = data.get("col_index")
    value = data.get("value", "")

    if sheet_index is None or row_index is None or col_index is None:
        return jsonify({"ok": False, "error": "Missing indices"}), 400

    # Check access
    doc = get_shared_doc(db, doc_id)
    if not doc:
        return jsonify({"ok": False, "error": "Document not found"}), 404

    user = g.user
    is_admin = user.get("role") == "admin"
    is_assigned = user["_id"] in doc.get("assigned_faculty_ids", [])

    if not is_admin and not is_assigned:
        return jsonify({"ok": False, "error": "Access denied"}), 403

    success = update_cell(
        db, doc_id, sheet_index, row_index, col_index, value,
        str(user["_id"]), user["name"],
    )
    return jsonify({"ok": success})


@api_bp.route("/shared-doc/<doc_id>/add-row", methods=["POST"])
@login_required()
def api_add_row(doc_id):
    """Add a new empty row to a sheet."""
    db = get_db()
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"ok": False, "error": "Invalid JSON"}), 400

    sheet_index = data.get("sheet_index", 0)

    doc = get_shared_doc(db, doc_id)
    if not doc:
        return jsonify({"ok": False, "error": "Document not found"}), 404

    user = g.user
    is_admin = user.get("role") == "admin"
    is_assigned = user["_id"] in doc.get("assigned_faculty_ids", [])

    if not is_admin and not is_assigned:
        return jsonify({"ok": False, "error": "Access denied"}), 403

    success = add_row(db, doc_id, sheet_index)
    return jsonify({"ok": success})


@api_bp.route("/shared-doc/<doc_id>/data")
@login_required()
def get_doc_data(doc_id):
    """Poll for the latest document data (used for live refresh)."""
    db = get_db()
    doc = get_shared_doc(db, doc_id)
    if not doc:
        return jsonify({"ok": False, "error": "Document not found"}), 404

    user = g.user
    is_admin = user.get("role") == "admin"
    is_assigned = user["_id"] in doc.get("assigned_faculty_ids", [])

    if not is_admin and not is_assigned:
        return jsonify({"ok": False, "error": "Access denied"}), 403

    # Send only the sheet data
    sheets = []
    for sheet in doc.get("sheets", []):
        if not sheet or not isinstance(sheet, dict):
            continue
        sheets.append({
            "name": sheet.get("name", "Sheet"),
            "headers": sheet.get("headers", []),
            "col_count": sheet.get("col_count", 0),
            "rows": [
                {"row_index": r["row_index"], "cells": r["cells"]}
                for r in sheet.get("rows", [])
            ],
        })

    return jsonify({
        "ok": True,
        "updated_at": doc["updated_at"].isoformat() if doc.get("updated_at") else None,
        "last_edited_by_name": doc.get("last_edited_by_name"),
        "sheets": sheets,
    })

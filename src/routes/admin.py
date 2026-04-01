from pathlib import Path

from bson import ObjectId
from flask import Blueprint, current_app, flash, g, redirect, render_template, request, send_file, url_for

from src.db import get_db
from src.decorators import login_required
from src.financial_year import get_financial_year
from src.services.archive_service import (
    archive_and_reset,
    archive_record_by_id,
    list_archive_years,
    list_archives_by_year,
)
from src.services.assignment_service import (
    admin_dashboard_stats,
    assignment_by_id,
    create_assignment,
    list_admin_assignments,
    list_faculty_assignments,
    submission_by_id,
)
from src.services.file_service import absolute_from_relative, save_uploaded_file
from src.services.preview_service import build_file_preview
from src.services.shared_doc_service import (
    create_shared_document,
    delete_shared_doc,
    export_to_excel,
    get_shared_doc,
    list_shared_docs_for_admin,
    parse_excel_to_sheets,
)
from src.services.user_service import get_user_by_id, list_faculty
from src.utils import allowed_file

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/dashboard")
@login_required(role="admin")
def dashboard():
    db = get_db()
    faculty_members = list_faculty(db)
    stats = admin_dashboard_stats(db)

    # Enrich each faculty with task counts for the card grid
    for faculty in faculty_members:
        task_count = db.assignments.count_documents(
            {"faculty_id": faculty["_id"], "is_active": True}
        )
        submitted_count = db.assignments.count_documents(
            {"faculty_id": faculty["_id"], "is_active": True, "status": {"$in": ["submitted", "resubmitted"]}}
        )
        faculty["task_count"] = task_count
        faculty["submitted_count"] = submitted_count
        faculty["pending_count"] = task_count - submitted_count

    return render_template(
        "admin/dashboard.html",
        faculty_members=faculty_members,
        stats=stats,
    )


@admin_bp.route("/faculty/<faculty_id>")
@login_required(role="admin")
def faculty_profile(faculty_id):
    db = get_db()
    faculty = get_user_by_id(db, faculty_id)
    if not faculty or faculty.get("role") != "faculty":
        flash("Faculty member not found.", "danger")
        return redirect(url_for("admin.dashboard"))

    assignments = list_faculty_assignments(db, faculty_id)
    submitted_count = sum(
        1 for a in assignments if a.get("status") in ("submitted", "resubmitted")
    )
    pending_count = len(assignments) - submitted_count

    return render_template(
        "admin/faculty_profile.html",
        faculty=faculty,
        assignments=assignments,
        submitted_count=submitted_count,
        pending_count=pending_count,
        financial_year=get_financial_year(),
    )


@admin_bp.route("/assign-task", methods=["POST"])
@login_required(role="admin")
def assign_task():
    db = get_db()

    faculty_id = request.form.get("faculty_id", "").strip()
    task_title = request.form.get("task_title", "").strip()
    file = request.files.get("template_file")

    if not faculty_id:
        flash("Please select a faculty member.", "danger")
        return redirect(url_for("admin.dashboard"))

    if not file or not file.filename:
        flash("Please upload a template file.", "danger")
        return redirect(url_for("admin.dashboard"))

    if not allowed_file(file.filename, set(current_app.config["ALLOWED_EXTENSIONS"])):
        flash("Only Word/Excel templates are allowed (.doc, .docx, .xls, .xlsx).", "danger")
        return redirect(url_for("admin.dashboard"))

    try:
        faculty = db.users.find_one({"_id": ObjectId(faculty_id), "role": "faculty", "is_active": True})
    except Exception:
        faculty = None

    if not faculty:
        flash("Selected faculty member was not found.", "danger")
        return redirect(url_for("admin.dashboard"))

    if not task_title:
        task_title = Path(file.filename).stem

    saved_file = save_uploaded_file(file, ["templates", faculty["username"]])
    create_assignment(db, faculty, task_title, saved_file, str(g.user["_id"]))

    flash(f"Template assigned successfully to {faculty['name']}.", "success")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/download/template/<assignment_id>")
@login_required(role="admin")
def download_template(assignment_id):
    db = get_db()
    assignment = assignment_by_id(db, assignment_id)
    if not assignment:
        flash("Assignment not found.", "danger")
        return redirect(url_for("admin.dashboard"))

    file_meta = assignment["template_file"]
    abs_path = absolute_from_relative(file_meta["relative_path"])
    if not abs_path.exists():
        flash("Template file not found on disk.", "danger")
        return redirect(url_for("admin.dashboard"))

    return send_file(abs_path, as_attachment=True, download_name=file_meta["original_name"])


@admin_bp.route("/download/submission/<assignment_id>")
@login_required(role="admin")
def download_submission(assignment_id):
    db = get_db()
    assignment = assignment_by_id(db, assignment_id)
    if not assignment or not assignment.get("latest_submission_id"):
        flash("No submission available yet.", "warning")
        return redirect(url_for("admin.dashboard"))

    submission = submission_by_id(db, str(assignment["latest_submission_id"]))
    if not submission:
        flash("Submission record not found.", "danger")
        return redirect(url_for("admin.dashboard"))

    file_meta = submission["submission_file"]
    abs_path = absolute_from_relative(file_meta["relative_path"])
    if not abs_path.exists():
        flash("Submission file not found on disk.", "danger")
        return redirect(url_for("admin.dashboard"))

    return send_file(abs_path, as_attachment=True, download_name=file_meta["original_name"])


@admin_bp.route("/preview/submission/<assignment_id>")
@login_required(role="admin")
def preview_submission(assignment_id):
    db = get_db()
    assignment = assignment_by_id(db, assignment_id)
    if not assignment or not assignment.get("latest_submission_id"):
        flash("No submission available for preview.", "warning")
        return redirect(url_for("admin.dashboard"))

    submission = submission_by_id(db, str(assignment["latest_submission_id"]))
    if not submission:
        flash("Submission record not found.", "danger")
        return redirect(url_for("admin.dashboard"))

    preview = build_file_preview(submission["submission_file"]["relative_path"])
    return render_template(
        "admin/submission_preview.html",
        assignment=assignment,
        submission=submission,
        preview=preview,
    )


@admin_bp.route("/archive/reset", methods=["POST"])
@login_required(role="admin")
def archive_reset():
    db = get_db()
    result = archive_and_reset(db, str(g.user["_id"]))

    flash(
        f"Archive complete. {result['archived_count']} records archived, {result['reset_count']} assignments reset to template-only state.",
        "success",
    )
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/history")
@login_required(role="admin")
def history():
    db = get_db()
    years = list_archive_years(db)
    return render_template("admin/history.html", years=years)


@admin_bp.route("/history/<financial_year>")
@login_required(role="admin")
def history_year(financial_year):
    db = get_db()
    records = list_archives_by_year(db, financial_year)
    return render_template("admin/history_year.html", financial_year=financial_year, records=records)


@admin_bp.route("/history/download/<record_id>")
@login_required(role="admin")
def history_download(record_id):
    db = get_db()
    record = archive_record_by_id(db, record_id)
    if not record:
        flash("Archive record not found.", "danger")
        return redirect(url_for("admin.history"))

    file_meta = record["submission_file"]
    abs_path = absolute_from_relative(file_meta["relative_path"])
    if not abs_path.exists():
        flash("Archived file not found on disk.", "danger")
        return redirect(url_for("admin.history_year", financial_year=record["financial_year"]))

    return send_file(abs_path, as_attachment=True, download_name=file_meta["original_name"])


# ── Shared Live Documents ───────────────────────────────────────────


@admin_bp.route("/shared-docs")
@login_required(role="admin")
def shared_docs():
    db = get_db()
    docs = list_shared_docs_for_admin(db)
    faculty_members = list_faculty(db)
    return render_template(
        "admin/shared_docs.html",
        docs=docs,
        faculty_members=faculty_members,
    )


@admin_bp.route("/shared-docs/create", methods=["POST"])
@login_required(role="admin")
def create_shared_doc():
    db = get_db()
    title = request.form.get("title", "").strip()
    faculty_ids = request.form.getlist("faculty_ids")
    file = request.files.get("excel_file")

    if not title:
        flash("Please enter a document title.", "danger")
        return redirect(url_for("admin.shared_docs"))

    if not faculty_ids:
        flash("Please select at least one faculty member.", "danger")
        return redirect(url_for("admin.shared_docs"))

    if not file or not file.filename:
        flash("Please upload an Excel file.", "danger")
        return redirect(url_for("admin.shared_docs"))

    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext != "xlsx":
        flash("Live Collaboration only supports modern Excel files (.xlsx). If you have an old .xls file, please 'Save As' .xlsx in Excel first.", "warning")
        return redirect(url_for("admin.shared_docs"))

    try:
        sheets = parse_excel_to_sheets(file)
    except Exception as e:
        flash(f"Could not parse the Excel file: {e}", "danger")
        return redirect(url_for("admin.shared_docs"))

    if not sheets:
        flash("The Excel file has no data.", "danger")
        return redirect(url_for("admin.shared_docs"))

    create_shared_document(db, title, file.filename, sheets, faculty_ids, str(g.user["_id"]))
    flash(f"Shared document '{title}' created and assigned to {len(faculty_ids)} faculty member(s).", "success")
    return redirect(url_for("admin.shared_docs"))


@admin_bp.route("/shared-docs/<doc_id>")
@login_required(role="admin")
def view_shared_doc(doc_id):
    db = get_db()
    doc = get_shared_doc(db, doc_id)
    if not doc:
        flash("Document not found.", "danger")
        return redirect(url_for("admin.shared_docs"))

    # Get assigned faculty names
    assigned_faculty = list(
        db.users.find({"_id": {"$in": doc["assigned_faculty_ids"]}})
    )

    return render_template(
        "admin/shared_doc_editor.html",
        doc=doc,
        assigned_faculty=assigned_faculty,
        readonly=False,
    )


@admin_bp.route("/shared-docs/<doc_id>/export")
@login_required(role="admin")
def export_shared_doc(doc_id):
    db = get_db()
    doc = get_shared_doc(db, doc_id)
    if not doc:
        flash("Document not found.", "danger")
        return redirect(url_for("admin.shared_docs"))

    output = export_to_excel(doc)
    download_name = doc.get("original_filename", "export.xlsx")
    if not download_name.endswith(".xlsx"):
        download_name = download_name.rsplit(".", 1)[0] + ".xlsx"

    return send_file(
        output,
        as_attachment=True,
        download_name=f"live_{download_name}",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@admin_bp.route("/shared-docs/<doc_id>/delete", methods=["POST"])
@login_required(role="admin")
def delete_shared_doc_route(doc_id):
    db = get_db()
    delete_shared_doc(db, doc_id)
    flash("Shared document deleted.", "success")
    return redirect(url_for("admin.shared_docs"))

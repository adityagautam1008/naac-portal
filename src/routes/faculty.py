from flask import Blueprint, current_app, flash, g, redirect, render_template, request, send_file, url_for

from src.db import get_db
from src.decorators import login_required
from src.financial_year import get_financial_year
from src.services.assignment_service import assignment_by_id, list_faculty_assignments, submit_assignment, submission_by_id
from src.services.shared_doc_service import get_shared_doc, list_shared_docs_for_faculty
from src.services.file_service import absolute_from_relative, save_uploaded_file
from src.utils import allowed_file

faculty_bp = Blueprint("faculty", __name__, url_prefix="/faculty")


@faculty_bp.route("/dashboard")
@login_required(role="faculty")
def dashboard():
    db = get_db()
    assignments = list_faculty_assignments(db, str(g.user["_id"]))
    shared_docs = list_shared_docs_for_faculty(db, str(g.user["_id"]))
    return render_template(
        "faculty/dashboard.html",
        assignments=assignments,
        shared_docs=shared_docs
    )


@faculty_bp.route("/shared-docs/<doc_id>")
@login_required(role="faculty")
def view_shared_doc(doc_id):
    db = get_db()
    doc = get_shared_doc(db, doc_id)
    if not doc or g.user["_id"] not in doc.get("assigned_faculty_ids", []):
        flash("Document not found or access denied.", "danger")
        return redirect(url_for("faculty.dashboard"))

    return render_template(
        "faculty/shared_doc_editor.html",
        doc=doc,
        readonly=False
    )


@faculty_bp.route("/download/template/<assignment_id>")
@login_required(role="faculty")
def download_template(assignment_id):
    db = get_db()
    assignment = assignment_by_id(db, assignment_id)
    if not assignment or str(assignment["faculty_id"]) != str(g.user["_id"]):
        flash("Assignment not found.", "danger")
        return redirect(url_for("faculty.dashboard"))

    file_meta = assignment["template_file"]
    abs_path = absolute_from_relative(file_meta["relative_path"])
    if not abs_path.exists():
        flash("Template file not found on disk.", "danger")
        return redirect(url_for("faculty.dashboard"))

    return send_file(abs_path, as_attachment=True, download_name=file_meta["original_name"])


@faculty_bp.route("/download/submission/<assignment_id>")
@login_required(role="faculty")
def download_submission(assignment_id):
    db = get_db()
    assignment = assignment_by_id(db, assignment_id)
    if not assignment or str(assignment["faculty_id"]) != str(g.user["_id"]):
        flash("Assignment not found.", "danger")
        return redirect(url_for("faculty.dashboard"))

    latest_submission_id = assignment.get("latest_submission_id")
    if not latest_submission_id:
        flash("No submission uploaded yet.", "warning")
        return redirect(url_for("faculty.dashboard"))

    submission = submission_by_id(db, str(latest_submission_id))
    if not submission:
        flash("Submission record not found.", "danger")
        return redirect(url_for("faculty.dashboard"))

    file_meta = submission["submission_file"]
    abs_path = absolute_from_relative(file_meta["relative_path"])
    if not abs_path.exists():
        flash("Submission file not found on disk.", "danger")
        return redirect(url_for("faculty.dashboard"))

    return send_file(abs_path, as_attachment=True, download_name=file_meta["original_name"])


@faculty_bp.route("/submit/<assignment_id>", methods=["POST"])
@login_required(role="faculty")
def submit_file(assignment_id):
    db = get_db()
    assignment = assignment_by_id(db, assignment_id)
    if not assignment or str(assignment["faculty_id"]) != str(g.user["_id"]):
        flash("Assignment not found.", "danger")
        return redirect(url_for("faculty.dashboard"))

    file = request.files.get("submission_file")
    if not file or not file.filename:
        flash("Please choose a file to submit.", "danger")
        return redirect(url_for("faculty.dashboard"))

    if not allowed_file(file.filename, set(current_app.config["ALLOWED_EXTENSIONS"])):
        flash("Only Word/Excel files are allowed (.doc, .docx, .xls, .xlsx).", "danger")
        return redirect(url_for("faculty.dashboard"))

    current_year = get_financial_year()
    saved_file = save_uploaded_file(
        file,
        ["submissions", current_year, g.user["username"], str(assignment["_id"])],
    )

    _submission_id, version = submit_assignment(db, assignment, str(g.user["_id"]), saved_file)

    if version == 1:
        flash("Submission sent successfully to admin.", "success")
    else:
        flash(f"Re-submission successful. Version updated to v{version}.", "success")

    return redirect(url_for("faculty.dashboard"))

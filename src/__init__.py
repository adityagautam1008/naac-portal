from flask import Flask, flash, g, redirect, session, url_for

from src.config import Config
from src.db import get_db, init_db_app
from src.financial_year import get_financial_year
from src.routes import admin_bp, api_bp, auth_bp, faculty_bp, public_bp
from src.services.archive_service import ensure_archive_indexes
from src.services.assignment_service import ensure_assignment_indexes
from src.services.shared_doc_service import ensure_shared_doc_indexes
from src.services.user_service import (
    ensure_default_admin,
    ensure_user_indexes,
    get_user_by_id,
)
from src.utils import ensure_upload_dirs, format_datetime


def create_app():
    import os
    root_path = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    app = Flask(
        __name__,
        template_folder=os.path.join(root_path, "templates"),
        static_folder=os.path.join(root_path, "static"),
    )
    app.config.from_object(Config)

    ensure_upload_dirs(app)
    init_db_app(app)

    app.jinja_env.filters["fmt_datetime"] = format_datetime
    app.jinja_env.globals["current_financial_year"] = get_financial_year

    app.register_blueprint(public_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(faculty_bp)
    app.register_blueprint(api_bp)

    @app.before_request
    def load_logged_in_user():
        g.user = None

        user_id = session.get("user_id")
        if not user_id:
            return

        db = get_db()
        user = get_user_by_id(db, user_id)
        if not user:
            session.clear()
            return
        g.user = user

    @app.route("/admin")
    def admin_shortcut():
        if not g.get("user"):
            return redirect(url_for("auth.admin_login"))
        return redirect(url_for("admin.dashboard"))

    @app.route("/faculty")
    def faculty_shortcut():
        if not g.get("user"):
            return redirect(url_for("auth.faculty_login"))
        return redirect(url_for("faculty.dashboard"))

    @app.errorhandler(413)
    def file_too_large(_error):
        flash("Uploaded file is too large.", "danger")
        if g.get("user") and g.user.get("role") == "faculty":
            return redirect(url_for("faculty.dashboard"))
        if g.get("user") and g.user.get("role") == "admin":
            return redirect(url_for("admin.dashboard"))
        return redirect(url_for("public.choose_panel"))

    with app.app_context():
        db = get_db()
        ensure_user_indexes(db)
        ensure_assignment_indexes(db)
        ensure_archive_indexes(db)
        ensure_shared_doc_indexes(db)
        ensure_default_admin(
            db,
            app.config["DEFAULT_ADMIN_USERNAME"],
            app.config["DEFAULT_ADMIN_PASSWORD"],
        )

    return app

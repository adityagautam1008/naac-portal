from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for

from src.db import get_db
from src.services.user_service import authenticate_user

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


def _do_login(role):
    if g.user and g.user.get("role") == role:
        if role == "admin":
            return redirect(url_for("admin.dashboard"))
        return redirect(url_for("faculty.dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username or not password:
            flash("Username and password are required.", "danger")
            return render_template("auth/login.html", role=role)

        db = get_db()
        user = authenticate_user(db, username, password, role)
        if not user:
            flash("Invalid credentials.", "danger")
            return render_template("auth/login.html", role=role)

        session.clear()
        session["user_id"] = str(user["_id"])
        session["role"] = role

        flash("Login successful.", "success")
        if role == "admin":
            return redirect(url_for("admin.dashboard"))
        return redirect(url_for("faculty.dashboard"))

    return render_template("auth/login.html", role=role)


@auth_bp.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    return _do_login("admin")


@auth_bp.route("/faculty/login", methods=["GET", "POST"])
def faculty_login():
    return _do_login("faculty")


@auth_bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("Logged out successfully.", "success")
    return redirect(url_for("public.choose_panel"))

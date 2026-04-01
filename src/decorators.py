from functools import wraps

from flask import flash, g, redirect, url_for


def login_required(role=None):
    def decorator(view_func):
        @wraps(view_func)
        def wrapped(*args, **kwargs):
            if g.user is None:
                flash("Please login first.", "warning")
                return redirect(url_for("public.choose_panel"))
            if role and g.user.get("role") != role:
                flash("You are not authorized for this section.", "danger")
                return redirect(url_for("public.choose_panel"))
            return view_func(*args, **kwargs)

        return wrapped

    return decorator

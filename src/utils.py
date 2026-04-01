from datetime import datetime
from pathlib import Path


def allowed_file(filename, allowed_extensions):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in allowed_extensions


def ensure_upload_dirs(app):
    root = Path(app.config["UPLOAD_ROOT_ABS"])
    (root / "templates").mkdir(parents=True, exist_ok=True)
    (root / "submissions").mkdir(parents=True, exist_ok=True)
    (root / "archives").mkdir(parents=True, exist_ok=True)


def now_utc():
    return datetime.utcnow()


def format_datetime(value):
    if not value:
        return "-"
    try:
        return value.strftime("%d %b %Y, %I:%M %p")
    except Exception:
        return str(value)

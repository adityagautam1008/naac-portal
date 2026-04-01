import shutil
from pathlib import Path
from uuid import uuid4

from flask import current_app
from werkzeug.utils import secure_filename


def upload_root():
    return Path(current_app.config["UPLOAD_ROOT_ABS"])


def ensure_dir(path: Path):
    path.mkdir(parents=True, exist_ok=True)


def save_uploaded_file(file_storage, folder_parts):
    base_name = secure_filename(file_storage.filename)
    if not base_name:
        raise ValueError("Invalid filename")

    extension = base_name.rsplit(".", 1)[1].lower()
    generated_name = f"{uuid4().hex}.{extension}"

    relative_dir = Path(*folder_parts)
    destination_dir = upload_root() / relative_dir
    ensure_dir(destination_dir)

    absolute_path = destination_dir / generated_name
    file_storage.save(absolute_path)

    return {
        "original_name": base_name,
        "stored_name": generated_name,
        "relative_path": str((relative_dir / generated_name).as_posix()),
    }


def absolute_from_relative(relative_path):
    return upload_root() / Path(relative_path)


def copy_submission_to_archive(submission_relative_path, financial_year, faculty_username):
    source = absolute_from_relative(submission_relative_path)
    if not source.exists():
        raise FileNotFoundError("Submission file not found for archive")

    archive_dir = upload_root() / "archives" / financial_year / faculty_username
    ensure_dir(archive_dir)

    target_name = f"{uuid4().hex}_{source.name}"
    target_path = archive_dir / target_name
    shutil.copy2(source, target_path)

    return str((Path("archives") / financial_year / faculty_username / target_name).as_posix())

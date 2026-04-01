import os
from pathlib import Path

from dotenv import load_dotenv


load_dotenv()


class Config:
    BASE_DIR = Path(__file__).resolve().parent.parent

    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-me")
    MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
    MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "punjabi_university_portal")

    DEFAULT_ADMIN_USERNAME = os.getenv("DEFAULT_ADMIN_USERNAME", "admin")
    DEFAULT_ADMIN_PASSWORD = os.getenv("DEFAULT_ADMIN_PASSWORD", "Admin@123")

    UPLOAD_ROOT = os.getenv("UPLOAD_ROOT", "uploads")
    UPLOAD_ROOT_ABS = (BASE_DIR / UPLOAD_ROOT).resolve()

    max_content_length_mb = int(os.getenv("MAX_CONTENT_LENGTH_MB", "20"))
    MAX_CONTENT_LENGTH = max_content_length_mb * 1024 * 1024

    ALLOWED_EXTENSIONS = {"doc", "docx", "xls", "xlsx"}

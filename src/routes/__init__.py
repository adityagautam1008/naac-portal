from src.routes.admin import admin_bp
from src.routes.api import api_bp
from src.routes.auth import auth_bp
from src.routes.faculty import faculty_bp
from src.routes.public import public_bp

__all__ = ["public_bp", "auth_bp", "admin_bp", "faculty_bp", "api_bp"]

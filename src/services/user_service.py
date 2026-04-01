from bson import ObjectId
from pymongo import ASCENDING
from werkzeug.security import check_password_hash, generate_password_hash

from src.utils import now_utc


def ensure_user_indexes(db):
    db.users.create_index([("username", ASCENDING), ("role", ASCENDING)], unique=True)


def create_user(db, name, username, password, role="faculty", employee_code=None):
    username = username.strip().lower()
    document = {
        "name": name.strip(),
        "username": username,
        "password_hash": generate_password_hash(password),
        "role": role,
        "employee_code": employee_code,
        "created_at": now_utc(),
        "updated_at": now_utc(),
        "is_active": True,
    }
    return db.users.insert_one(document)


def get_user_by_id(db, user_id):
    try:
        oid = ObjectId(user_id)
    except Exception:
        return None
    return db.users.find_one({"_id": oid})


def get_user_by_username_role(db, username, role):
    return db.users.find_one(
        {
            "username": username.strip().lower(),
            "role": role,
            "is_active": True,
        }
    )


def authenticate_user(db, username, password, role):
    user = get_user_by_username_role(db, username, role)
    if not user:
        return None
    if not check_password_hash(user.get("password_hash", ""), password):
        return None
    return user


def list_faculty(db):
    return list(db.users.find({"role": "faculty", "is_active": True}).sort("name", ASCENDING))


def ensure_default_admin(db, username, password):
    existing_admin = db.users.find_one({"username": username.lower(), "role": "admin"})
    if existing_admin:
        return existing_admin

    create_user(
        db=db,
        name="System Administrator",
        username=username.lower(),
        password=password,
        role="admin",
        employee_code="ADM-001",
    )
    return db.users.find_one({"username": username.lower(), "role": "admin"})

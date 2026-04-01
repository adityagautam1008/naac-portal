import argparse
import os

from dotenv import load_dotenv
from pymongo import MongoClient
from werkzeug.security import generate_password_hash

from src.services.assignment_service import ensure_assignment_indexes
from src.services.archive_service import ensure_archive_indexes
from src.services.user_service import ensure_default_admin, ensure_user_indexes
from src.utils import now_utc


load_dotenv()


FACULTY_SEED = [
    {"name": "Dr. Amarjit Singh", "username": "amarjit.singh", "password": "Faculty@1001", "employee_code": "FAC-001"},
    {"name": "Dr. Baljeet Kaur", "username": "baljeet.kaur", "password": "Faculty@1002", "employee_code": "FAC-002"},
    {"name": "Dr. Charanjit Gill", "username": "charanjit.gill", "password": "Faculty@1003", "employee_code": "FAC-003"},
    {"name": "Dr. Davinder Pal", "username": "davinder.pal", "password": "Faculty@1004", "employee_code": "FAC-004"},
    {"name": "Dr. Ekta Sharma", "username": "ekta.sharma", "password": "Faculty@1005", "employee_code": "FAC-005"},
    {"name": "Dr. Fatehdeep Kaur", "username": "fatehdeep.kaur", "password": "Faculty@1006", "employee_code": "FAC-006"},
    {"name": "Dr. Gagandeep Singh", "username": "gagandeep.singh", "password": "Faculty@1007", "employee_code": "FAC-007"},
    {"name": "Dr. Harpreet Kaur", "username": "harpreet.kaur", "password": "Faculty@1008", "employee_code": "FAC-008"},
    {"name": "Dr. Inderjeet Singh", "username": "inderjeet.singh", "password": "Faculty@1009", "employee_code": "FAC-009"},
    {"name": "Dr. Jasleen Kaur", "username": "jasleen.kaur", "password": "Faculty@1010", "employee_code": "FAC-010"},
    {"name": "Dr. Kamaldeep Singh", "username": "kamaldeep.singh", "password": "Faculty@1011", "employee_code": "FAC-011"},
    {"name": "Dr. Lovepreet Kaur", "username": "lovepreet.kaur", "password": "Faculty@1012", "employee_code": "FAC-012"},
    {"name": "Dr. Maninder Singh", "username": "maninder.singh", "password": "Faculty@1013", "employee_code": "FAC-013"},
    {"name": "Dr. Navjot Kaur", "username": "navjot.kaur", "password": "Faculty@1014", "employee_code": "FAC-014"},
    {"name": "Dr. Onkar Singh", "username": "onkar.singh", "password": "Faculty@1015", "employee_code": "FAC-015"},
    {"name": "Dr. Paramjit Kaur", "username": "paramjit.kaur", "password": "Faculty@1016", "employee_code": "FAC-016"},
    {"name": "Dr. Rajinder Singh", "username": "rajinder.singh", "password": "Faculty@1017", "employee_code": "FAC-017"},
    {"name": "Dr. Simran Kaur", "username": "simran.kaur", "password": "Faculty@1018", "employee_code": "FAC-018"},
    {"name": "Dr. Tejinder Pal", "username": "tejinder.pal", "password": "Faculty@1019", "employee_code": "FAC-019"},
    {"name": "Dr. Udayveer Singh", "username": "udayveer.singh", "password": "Faculty@1020", "employee_code": "FAC-020"},
]


def upsert_faculty_accounts(db, reset_passwords=False):
    created = 0
    updated = 0

    for faculty in FACULTY_SEED:
        existing = db.users.find_one({"username": faculty["username"], "role": "faculty"})

        if existing:
            update_doc = {
                "name": faculty["name"],
                "employee_code": faculty["employee_code"],
                "is_active": True,
                "updated_at": now_utc(),
            }
            if reset_passwords:
                update_doc["password_hash"] = generate_password_hash(faculty["password"])

            db.users.update_one({"_id": existing["_id"]}, {"$set": update_doc})
            updated += 1
            continue

        db.users.insert_one(
            {
                "name": faculty["name"],
                "username": faculty["username"],
                "password_hash": generate_password_hash(faculty["password"]),
                "role": "faculty",
                "employee_code": faculty["employee_code"],
                "created_at": now_utc(),
                "updated_at": now_utc(),
                "is_active": True,
            }
        )
        created += 1

    return created, updated


def main():
    parser = argparse.ArgumentParser(description="Seed admin and faculty credentials")
    parser.add_argument(
        "--reset-passwords",
        action="store_true",
        help="Reset passwords for already existing faculty records",
    )
    args = parser.parse_args()

    mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017")
    db_name = os.getenv("MONGO_DB_NAME", "punjabi_university_portal")

    client = MongoClient(mongo_uri)
    db = client[db_name]

    ensure_user_indexes(db)
    ensure_assignment_indexes(db)
    ensure_archive_indexes(db)

    ensure_default_admin(
        db,
        os.getenv("DEFAULT_ADMIN_USERNAME", "admin"),
        os.getenv("DEFAULT_ADMIN_PASSWORD", "Admin@123"),
    )

    created, updated = upsert_faculty_accounts(db, reset_passwords=args.reset_passwords)

    print("\nSeed completed successfully")
    print(f"Created faculty users : {created}")
    print(f"Updated faculty users : {updated}\n")

    print("Admin credentials")
    print(f"Username: {os.getenv('DEFAULT_ADMIN_USERNAME', 'admin')}")
    print(f"Password: {os.getenv('DEFAULT_ADMIN_PASSWORD', 'Admin@123')}\n")

    print("Sample faculty credentials (20 users)")
    for faculty in FACULTY_SEED:
        print(
            f"- {faculty['name']} | username: {faculty['username']} | password: {faculty['password']} | code: {faculty['employee_code']}"
        )

    client.close()


if __name__ == "__main__":
    main()

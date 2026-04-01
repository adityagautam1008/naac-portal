import argparse
import os
from datetime import date

from dotenv import load_dotenv
from pymongo import MongoClient

from src.services.archive_service import archive_and_reset


load_dotenv()


def main():
    parser = argparse.ArgumentParser(
        description="Auto archive and reset faculty submissions at financial year boundary"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Run archive/reset even if today is not 1 April",
    )
    args = parser.parse_args()

    today = date.today()
    if not args.force and not (today.month == 4 and today.day == 1):
        print("Today is not 1 April. Auto yearly reset skipped.")
        return

    mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017")
    db_name = os.getenv("MONGO_DB_NAME", "punjabi_university_portal")

    client = MongoClient(mongo_uri)
    db = client[db_name]

    run_tag = today.isoformat()
    existing = db.archive_runs.find_one({"auto_job_date": run_tag})
    if existing:
        print(f"Auto yearly reset already executed for {run_tag}.")
        client.close()
        return

    admin_user = db.users.find_one({"role": "admin", "is_active": True})
    if not admin_user:
        print("No active admin user found. Aborting.")
        client.close()
        return

    result = archive_and_reset(db, str(admin_user["_id"]))
    db.archive_runs.update_one(
        {"_id": result["run_id"]},
        {"$set": {"auto_job_date": run_tag, "trigger": "auto-script"}},
    )

    print(
        f"Auto archive done. Archived: {result['archived_count']} | Reset: {result['reset_count']} | Date: {run_tag}"
    )

    client.close()


if __name__ == "__main__":
    main()

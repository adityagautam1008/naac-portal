from bson import ObjectId
from pymongo import ASCENDING, DESCENDING

from src.financial_year import get_financial_year
from src.services.file_service import copy_submission_to_archive
from src.utils import now_utc


def ensure_archive_indexes(db):
    db.archive_records.create_index([("financial_year", DESCENDING), ("archived_at", DESCENDING)])
    db.archive_records.create_index([("archived_from_submission_id", ASCENDING)], unique=True)
    db.archive_runs.create_index([("run_at", DESCENDING)])


def archive_and_reset(db, admin_user_id):
    assignments = list(db.assignments.find({"is_active": True}))
    archived_count = 0
    reset_count = 0
    run_time = now_utc()

    for assignment in assignments:
        latest_submission_id = assignment.get("latest_submission_id")
        if not latest_submission_id:
            continue

        submission = db.submissions.find_one({"_id": latest_submission_id})
        if not submission:
            continue

        already_archived = db.archive_records.find_one(
            {"archived_from_submission_id": latest_submission_id}
        )
        if already_archived:
            db.assignments.update_one(
                {"_id": assignment["_id"]},
                {
                    "$set": {
                        "latest_submission_id": None,
                        "status": "assigned",
                        "updated_at": run_time,
                        "current_financial_year": get_financial_year(),
                    }
                },
            )
            reset_count += 1
            continue

        archived_file_relative = copy_submission_to_archive(
            submission["submission_file"]["relative_path"],
            submission["financial_year"],
            assignment["faculty_username"],
        )

        db.archive_records.insert_one(
            {
                "financial_year": submission["financial_year"],
                "assignment_id": assignment["_id"],
                "task_title": assignment["task_title"],
                "faculty_id": assignment["faculty_id"],
                "faculty_name": assignment["faculty_name"],
                "faculty_username": assignment["faculty_username"],
                "template_file": assignment["template_file"],
                "submission_file": {
                    "original_name": submission["submission_file"]["original_name"],
                    "stored_name": submission["submission_file"]["stored_name"],
                    "relative_path": archived_file_relative,
                },
                "version": submission.get("version", 1),
                "submitted_at": submission.get("submitted_at"),
                "archived_at": run_time,
                "archived_by_admin_id": ObjectId(admin_user_id),
                "archived_from_submission_id": latest_submission_id,
            }
        )

        db.submissions.update_one(
            {"_id": latest_submission_id},
            {
                "$set": {
                    "is_archived": True,
                    "archived_at": run_time,
                    "archived_financial_year": submission["financial_year"],
                }
            },
        )

        db.assignments.update_one(
            {"_id": assignment["_id"]},
            {
                "$set": {
                    "latest_submission_id": None,
                    "status": "assigned",
                    "updated_at": run_time,
                    "current_financial_year": get_financial_year(),
                }
            },
        )

        archived_count += 1
        reset_count += 1

    run_insert = db.archive_runs.insert_one(
        {
            "run_at": run_time,
            "run_by_admin_id": ObjectId(admin_user_id),
            "archived_count": archived_count,
            "reset_count": reset_count,
            "effective_financial_year": get_financial_year(),
        }
    )

    return {
        "archived_count": archived_count,
        "reset_count": reset_count,
        "run_at": run_time,
        "run_id": run_insert.inserted_id,
    }


def list_archive_years(db):
    pipeline = [
        {"$group": {"_id": "$financial_year", "count": {"$sum": 1}}},
        {"$sort": {"_id": -1}},
    ]
    rows = list(db.archive_records.aggregate(pipeline))
    return [{"financial_year": row["_id"], "count": row["count"]} for row in rows]


def list_archives_by_year(db, financial_year):
    return list(
        db.archive_records.find({"financial_year": financial_year}).sort(
            [("archived_at", DESCENDING), ("submitted_at", DESCENDING)]
        )
    )


def archive_record_by_id(db, record_id):
    try:
        oid = ObjectId(record_id)
    except Exception:
        return None
    return db.archive_records.find_one({"_id": oid})

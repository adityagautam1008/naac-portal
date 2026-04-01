from bson import ObjectId
from pymongo import ASCENDING, DESCENDING

from src.financial_year import get_financial_year
from src.utils import now_utc


def ensure_assignment_indexes(db):
    db.assignments.create_index([("faculty_id", ASCENDING)])
    db.assignments.create_index([("updated_at", DESCENDING)])
    db.submissions.create_index(
        [("assignment_id", ASCENDING), ("financial_year", ASCENDING), ("version", DESCENDING)]
    )
    db.submissions.create_index([("faculty_id", ASCENDING), ("submitted_at", DESCENDING)])


def create_assignment(db, faculty, task_title, template_file, admin_user_id):
    document = {
        "faculty_id": faculty["_id"],
        "faculty_name": faculty["name"],
        "faculty_username": faculty["username"],
        "task_title": task_title,
        "template_file": template_file,
        "status": "assigned",
        "latest_submission_id": None,
        "current_financial_year": get_financial_year(),
        "created_by_admin_id": ObjectId(admin_user_id),
        "created_at": now_utc(),
        "updated_at": now_utc(),
        "is_active": True,
    }
    result = db.assignments.insert_one(document)
    return result.inserted_id


def assignment_by_id(db, assignment_id):
    try:
        oid = ObjectId(assignment_id)
    except Exception:
        return None
    return db.assignments.find_one({"_id": oid, "is_active": True})


def submission_by_id(db, submission_id):
    try:
        oid = ObjectId(submission_id)
    except Exception:
        return None
    return db.submissions.find_one({"_id": oid})


def list_admin_assignments(db):
    assignments = list(
        db.assignments.find({"is_active": True}).sort([("updated_at", DESCENDING), ("created_at", DESCENDING)])
    )

    for assignment in assignments:
        latest = None
        latest_submission_id = assignment.get("latest_submission_id")
        if latest_submission_id:
            latest = db.submissions.find_one({"_id": latest_submission_id})
        assignment["latest_submission"] = latest

        year = assignment.get("current_financial_year", get_financial_year())
        assignment["submission_count_for_year"] = db.submissions.count_documents(
            {"assignment_id": assignment["_id"], "financial_year": year}
        )

    return assignments


def list_faculty_assignments(db, faculty_id):
    try:
        oid = ObjectId(faculty_id)
    except Exception:
        return []

    assignments = list(
        db.assignments.find({"faculty_id": oid, "is_active": True}).sort(
            [("updated_at", DESCENDING), ("created_at", DESCENDING)]
        )
    )

    for assignment in assignments:
        latest = None
        latest_submission_id = assignment.get("latest_submission_id")
        if latest_submission_id:
            latest = db.submissions.find_one({"_id": latest_submission_id})
        assignment["latest_submission"] = latest

        year = assignment.get("current_financial_year", get_financial_year())
        assignment["submission_count_for_year"] = db.submissions.count_documents(
            {"assignment_id": assignment["_id"], "financial_year": year}
        )

    return assignments


def submit_assignment(db, assignment, faculty_user_id, submission_file):
    assignment_id = assignment["_id"]
    financial_year = get_financial_year()

    existing_count = db.submissions.count_documents(
        {
            "assignment_id": assignment_id,
            "faculty_id": ObjectId(faculty_user_id),
            "financial_year": financial_year,
        }
    )
    version = existing_count + 1

    submission = {
        "assignment_id": assignment_id,
        "faculty_id": ObjectId(faculty_user_id),
        "financial_year": financial_year,
        "submission_file": submission_file,
        "version": version,
        "submitted_at": now_utc(),
        "is_archived": False,
    }
    inserted = db.submissions.insert_one(submission)

    new_status = "submitted" if version == 1 else "resubmitted"
    db.assignments.update_one(
        {"_id": assignment_id},
        {
            "$set": {
                "latest_submission_id": inserted.inserted_id,
                "status": new_status,
                "current_financial_year": financial_year,
                "updated_at": now_utc(),
            }
        },
    )

    return inserted.inserted_id, version


def admin_dashboard_stats(db):
    return {
        "faculty_count": db.users.count_documents({"role": "faculty", "is_active": True}),
        "assignment_count": db.assignments.count_documents({"is_active": True}),
        "submitted_count": db.assignments.count_documents({"status": {"$in": ["submitted", "resubmitted"]}}),
        "financial_year": get_financial_year(),
    }

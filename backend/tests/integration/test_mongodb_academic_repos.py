"""
Live isolated MongoDB integration tests for migrated Phase 3.2 PyMongo repositories.

Connects to an ephemeral isolated test database (`mathmax_test_remediation_<uuid>`)
and drops ONLY that ephemeral database on teardown. Never reads or modifies the
project's main `mathmax` database.
"""
from __future__ import annotations

import os
import uuid
from datetime import datetime, timezone

import pytest
from bson import ObjectId
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError

from app.db.indexes import ensure_indexes
from app.repositories.enrollment_repository import EnrollmentRepository
from app.repositories.paper_repository import PaperRepository
from app.repositories.reevaluation_repository import ReevaluationRepository
from app.repositories.subject_repository import SubjectRepository
from app.repositories.submission_repository import SubmissionRepository
from app.repositories.user_repository import UserRepository
from app.services.paper_service import PaperService
from app.services.subject_service import SubjectService


@pytest.fixture
def isolated_mongo_db():
    uri = os.environ.get("MATHMAX_TEST_MONGODB_URI", "mongodb://localhost:27017")
    db_name = f"mathmax_test_remediation_{uuid.uuid4().hex[:10]}"
    client = MongoClient(uri, serverSelectionTimeoutMS=2000)
    try:
        client.admin.command("ping")
    except (ConnectionFailure, ServerSelectionTimeoutError):
        client.close()
        pytest.skip("Local MongoDB is not available for live isolated integration tests.")

    db = client[db_name]
    try:
        yield db
    finally:
        client.drop_database(db_name)
        client.close()


def test_legacy_mongoose_docs_nulls_objectids_and_indexes(isolated_mongo_db):
    db = isolated_mongo_db

    # Pre-create a Mongoose-style index name conflict to test _safe_create_indexes
    db["subjects"].create_index([("joinCode", 1)], name="joinCode_1", unique=True, sparse=True)
    ensure_indexes(db)
    # Run idempotently a second time
    ensure_indexes(db)

    teacher_oid = ObjectId()
    student_oid = ObjectId()
    subject_oid = ObjectId()
    paper_oid = ObjectId()
    submission_oid = ObjectId()
    enrollment_oid = ObjectId()
    reeval_oid = ObjectId()
    now = datetime.now(timezone.utc)

    # Insert legacy Mongoose-shaped records (with ObjectId refs, passwordHash, null fields, "Q4")
    db["users"].insert_many([
        {
            "_id": teacher_oid,
            "name": "Legacy Teacher",
            "email": "legacy.teacher@test.io",
            "passwordHash": "$2b$10$abcdefghijklmnopqrstuv",
            "role": "teacher",
            "createdAt": now,
            "updatedAt": now,
        },
        {
            "_id": student_oid,
            "name": "Legacy Student",
            "email": "legacy.student@test.io",
            "passwordHash": "$2b$10$abcdefghijklmnopqrstuv",
            "role": "student",
            "createdAt": now,
            "updatedAt": now,
        },
    ])
    db["subjects"].insert_one({
        "_id": subject_oid,
        "name": "Legacy Algebra",
        "color": "#7c3aed",
        "joinCode": "LEG-1234",
        "teacherId": teacher_oid,
        "legacyExtra": "preserve-me",
        "createdAt": now,
        "updatedAt": now,
    })
    db["papers"].insert_one({
        "_id": paper_oid,
        "subjectId": subject_oid,
        "teacherId": teacher_oid,
        "title": "Legacy Paper No Deadline",
        "code": "LEG-LP-01",
        "deadline": None,
        "qpPath": "uploads/qp/legacy.pdf",
        "solutionPath": None,
        "legacyFlag": True,
        "createdAt": now,
        "updatedAt": now,
    })
    db["submissions"].insert_one({
        "_id": submission_oid,
        "paperId": paper_oid,
        "studentId": student_oid,
        "filePath": "uploads/answer/legacy_ans.pdf",
        "status": "submitted",
        "score": None,
        "feedback": None,
        "qBreakdown": [],
        "gradedAt": None,
        "createdAt": now,
        "updatedAt": now,
    })
    db["enrollments"].insert_one({
        "_id": enrollment_oid,
        "subjectId": subject_oid,
        "studentId": student_oid,
        "status": "approved",
        "resolvedAt": now,
        "createdAt": now,
        "updatedAt": now,
    })
    db["reevaluations"].insert_one({
        "_id": reeval_oid,
        "submissionId": submission_oid,
        "paperId": paper_oid,
        "studentId": student_oid,
        "question": "Q4",
        "reason": "Legacy string question field",
        "status": "pending",
        "teacherNote": None,
        "resolvedAt": None,
        "createdAt": now,
        "updatedAt": now,
    })

    user_repo = UserRepository(db)
    subject_repo = SubjectRepository(db)
    paper_repo = PaperRepository(db)
    sub_repo = SubmissionRepository(db)
    enr_repo = EnrollmentRepository(db)
    reeval_repo = ReevaluationRepository(db)

    # Read legacy users & ObjectId/string queries
    assert user_repo.find_by_id(str(teacher_oid)) is not None
    assert len(user_repo.find_by_ids([str(teacher_oid), str(student_oid)])) == 2

    subjects = subject_repo.find_by_teacher(str(teacher_oid))
    assert len(subjects) == 1
    assert subjects[0].id == str(subject_oid)

    paper = paper_repo.find_by_id_and_teacher(str(paper_oid), str(teacher_oid))
    assert paper is not None
    assert paper.deadline is None
    assert paper.qp_path == "uploads/qp/legacy.pdf"

    # Non-destructive update preserves legacyFlag
    paper.solution_path = "uploads/solution/sol.pdf"
    paper_repo.update(paper)
    raw_paper = db["papers"].find_one({"_id": paper_oid})
    assert raw_paper["legacyFlag"] is True
    assert raw_paper["solutionPath"] == "uploads/solution/sol.pdf"
    assert raw_paper["deadline"] is None

    # Submission with score=None and feedback=None deserializes cleanly
    sub = sub_repo.find_by_paper_and_student(str(paper_oid), str(student_oid))
    assert sub is not None
    assert sub.score is None
    assert sub.feedback is None

    # Counts via aggregation pipelines
    assert paper_repo.count_by_subjects([str(subject_oid)])[str(subject_oid)] == 1
    enrolled_map, pending_map = enr_repo.count_by_subjects([str(subject_oid)])
    assert enrolled_map[str(subject_oid)] == 1
    assert pending_map.get(str(subject_oid), 0) == 0

    # Reevaluation with legacy string "Q4" deserializes & matches duplicate query
    reeval = reeval_repo.find_by_submission_and_question(str(submission_oid), "Q4", str(student_oid))
    assert reeval is not None
    assert reeval.question == "Q4"


def test_live_mongo_cascading_deletes_and_isolation(isolated_mongo_db):
    db = isolated_mongo_db
    ensure_indexes(db)

    subject_repo = SubjectRepository(db)
    paper_repo = PaperRepository(db)
    sub_repo = SubmissionRepository(db)
    enr_repo = EnrollmentRepository(db)
    reeval_repo = ReevaluationRepository(db)

    sub_svc = SubjectService(subject_repo, paper_repo, sub_repo, enr_repo, reeval_repo)
    paper_svc = PaperService(paper_repo, subject_repo, sub_repo, enr_repo, reeval_repo)

    t1 = str(ObjectId())
    t2 = str(ObjectId())
    st = str(ObjectId())

    s1 = sub_svc.create_subject(t1, "Target Subject")
    s2 = sub_svc.create_subject(t2, "Untouched Subject")

    p1 = paper_svc.create_paper(t1, s1.id, "Paper 1", deadline=None)
    p2 = paper_svc.create_paper(t1, s1.id, "Paper 2", deadline="2028-01-01T00:00:00Z")
    p_other = paper_svc.create_paper(t2, s2.id, "Other Paper", deadline=None)

    db["enrollments"].insert_many([
        {"subjectId": ObjectId(s1.id), "studentId": ObjectId(st), "status": "approved", "createdAt": datetime.now(timezone.utc), "updatedAt": datetime.now(timezone.utc)},
        {"subjectId": ObjectId(s2.id), "studentId": ObjectId(st), "status": "approved", "createdAt": datetime.now(timezone.utc), "updatedAt": datetime.now(timezone.utc)},
    ])
    sub1_id = db["submissions"].insert_one({"paperId": ObjectId(p1.id), "studentId": ObjectId(st), "filePath": "a.pdf", "status": "graded", "score": 80, "createdAt": datetime.now(timezone.utc), "updatedAt": datetime.now(timezone.utc)}).inserted_id
    sub2_id = db["submissions"].insert_one({"paperId": ObjectId(p2.id), "studentId": ObjectId(st), "filePath": "b.pdf", "status": "graded", "score": 90, "createdAt": datetime.now(timezone.utc), "updatedAt": datetime.now(timezone.utc)}).inserted_id
    sub_other_id = db["submissions"].insert_one({"paperId": ObjectId(p_other.id), "studentId": ObjectId(st), "filePath": "c.pdf", "status": "graded", "score": 70, "createdAt": datetime.now(timezone.utc), "updatedAt": datetime.now(timezone.utc)}).inserted_id

    db["reevaluations"].insert_many([
        {"submissionId": sub1_id, "paperId": ObjectId(p1.id), "studentId": ObjectId(st), "question": "Q1", "reason": "r1", "status": "pending", "createdAt": datetime.now(timezone.utc), "updatedAt": datetime.now(timezone.utc)},
        {"submissionId": sub2_id, "paperId": ObjectId(p2.id), "studentId": ObjectId(st), "question": "Q2", "reason": "r2", "status": "pending", "createdAt": datetime.now(timezone.utc), "updatedAt": datetime.now(timezone.utc)},
        {"submissionId": sub_other_id, "paperId": ObjectId(p_other.id), "studentId": ObjectId(st), "question": "Q3", "reason": "r3", "status": "pending", "createdAt": datetime.now(timezone.utc), "updatedAt": datetime.now(timezone.utc)},
    ])

    # Clear deadline via PaperService.update_paper against real Mongo
    updated_p2 = paper_svc.update_paper(t1, p2.id, deadline=None, deadline_provided=True)
    assert updated_p2.deadline is None
    assert db["papers"].find_one({"_id": ObjectId(p2.id)})["deadline"] is None

    # Delete Paper 1 -> deletes sub1 + Q1 reeval only
    paper_svc.delete_paper(t1, p1.id)
    assert db["papers"].count_documents({"_id": ObjectId(p1.id)}) == 0
    assert db["submissions"].count_documents({"_id": sub1_id}) == 0
    assert db["reevaluations"].count_documents({"paperId": ObjectId(p1.id)}) == 0
    assert db["submissions"].count_documents({"_id": sub2_id}) == 1

    # Delete Subject 1 -> cascades to Paper 2, sub2, Q2 reeval, s1 enrollment
    sub_svc.delete_subject(t1, s1.id)
    assert db["subjects"].count_documents({"_id": ObjectId(s1.id)}) == 0
    assert db["papers"].count_documents({"subjectId": ObjectId(s1.id)}) == 0
    assert db["submissions"].count_documents({"_id": sub2_id}) == 0
    assert db["reevaluations"].count_documents({"paperId": ObjectId(p2.id)}) == 0
    assert db["enrollments"].count_documents({"subjectId": ObjectId(s1.id)}) == 0

    # Teacher 2's records completely preserved
    assert db["subjects"].count_documents({"_id": ObjectId(s2.id)}) == 1
    assert db["papers"].count_documents({"_id": ObjectId(p_other.id)}) == 1
    assert db["submissions"].count_documents({"_id": sub_other_id}) == 1
    assert db["reevaluations"].count_documents({"paperId": ObjectId(p_other.id)}) == 1
    assert db["enrollments"].count_documents({"subjectId": ObjectId(s2.id)}) == 1


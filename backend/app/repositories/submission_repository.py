"""
Submission repository — MongoDB access for the submissions collection.
Compatible with existing Mongoose documents.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from pymongo.collection import Collection
from pymongo.database import Database

from app.models.submission import Submission, SubmissionStatus

logger = logging.getLogger(__name__)
COLLECTION = "submissions"


def _to_object_id(val: str | ObjectId) -> ObjectId | str:
    if isinstance(val, ObjectId):
        return val
    try:
        return ObjectId(val)
    except Exception:
        return val


def _doc_to_submission(doc: dict[str, Any]) -> Submission:
    paper_id = doc.get("paperId") or doc.get("paper_id")
    student_id = doc.get("studentId") or doc.get("student_id")
    raw_status = doc.get("status", "submitted")
    try:
        status_enum = SubmissionStatus(raw_status)
    except Exception:
        status_enum = SubmissionStatus.SUBMITTED

    raw_score = doc.get("score")
    score = float(raw_score) if raw_score is not None else None
    raw_feedback = doc.get("feedback")

    raw_conf = doc.get("confidenceScore")
    if raw_conf is None:
        raw_conf = doc.get("confidence_score")

    return Submission(
        id=str(doc["_id"]),
        paper_id=str(paper_id) if paper_id else "",
        student_id=str(student_id) if student_id else "",
        file_path=doc.get("filePath") or doc.get("file_path") or "",
        status=status_enum,
        score=score,
        feedback=str(raw_feedback) if raw_feedback is not None else None,
        q_breakdown=doc.get("qBreakdown") or doc.get("q_breakdown") or [],
        evaluation_source=doc.get("evaluationSource") or doc.get("evaluation_source"),
        confidence_score=float(raw_conf) if raw_conf is not None else None,
        review_flags=list(doc.get("reviewFlags") or doc.get("review_flags") or []),
        overridden_by=str(doc.get("overriddenBy") or doc.get("overridden_by")) if (doc.get("overriddenBy") or doc.get("overridden_by")) else None,
        overridden_at=doc.get("overriddenAt") or doc.get("overridden_at"),
        graded_at=doc.get("gradedAt") or doc.get("graded_at"),
        created_at=doc.get("createdAt") or doc.get("created_at") or datetime.now(timezone.utc),
        updated_at=doc.get("updatedAt") or doc.get("updated_at") or datetime.now(timezone.utc),
    )


class SubmissionRepository:
    def __init__(self, db: Database) -> None:
        self._col: Collection = db[COLLECTION]

    def find_by_id(self, submission_id: str) -> Submission | None:
        try:
            oid = ObjectId(submission_id)
            doc = self._col.find_one({"$or": [{"_id": oid}, {"_id": submission_id}]})
        except Exception:
            doc = self._col.find_one({"_id": submission_id})
        return _doc_to_submission(doc) if doc else None

    def find_by_paper(self, paper_id: str) -> list[Submission]:
        p_oids = [paper_id]
        try:
            p_oids.append(ObjectId(paper_id))
        except Exception:
            pass

        cursor = self._col.find(
            {"$or": [{"paperId": {"$in": p_oids}}, {"paper_id": {"$in": p_oids}}]}
        ).sort("createdAt", -1)
        return [_doc_to_submission(doc) for doc in cursor]

    def find_by_file_path(self, file_path: str) -> Submission | None:
        doc = self._col.find_one(
            {"$or": [{"filePath": file_path}, {"file_path": file_path}]}
        )
        return _doc_to_submission(doc) if doc else None

    def find_by_papers(self, paper_ids: list[str]) -> list[Submission]:
        if not paper_ids:
            return []
        p_oids: list[Any] = []
        for pid in paper_ids:
            p_oids.append(pid)
            try:
                p_oids.append(ObjectId(pid))
            except Exception:
                pass

        cursor = self._col.find(
            {"$or": [{"paperId": {"$in": p_oids}}, {"paper_id": {"$in": p_oids}}]}
        ).sort("createdAt", -1)
        return [_doc_to_submission(doc) for doc in cursor]

    def find_by_paper_and_student(self, paper_id: str, student_id: str) -> Submission | None:
        p_oids = [paper_id]
        s_oids = [student_id]
        try:
            p_oids.append(ObjectId(paper_id))
        except Exception:
            pass
        try:
            s_oids.append(ObjectId(student_id))
        except Exception:
            pass

        query = {
            "$and": [
                {"$or": [{"paperId": {"$in": p_oids}}, {"paper_id": {"$in": p_oids}}]},
                {"$or": [{"studentId": {"$in": s_oids}}, {"student_id": {"$in": s_oids}}]},
            ]
        }
        doc = self._col.find_one(query)
        return _doc_to_submission(doc) if doc else None

    def find_by_student(self, student_id: str, status: str | None = None) -> list[Submission]:
        s_oids = [student_id]
        try:
            s_oids.append(ObjectId(student_id))
        except Exception:
            pass

        query: dict[str, Any] = {
            "$or": [{"studentId": {"$in": s_oids}}, {"student_id": {"$in": s_oids}}]
        }
        if status:
            query["status"] = status

        cursor = self._col.find(query).sort("gradedAt", -1)
        return [_doc_to_submission(doc) for doc in cursor]

    def count_by_paper(self, paper_id: str) -> int:
        p_oids = [paper_id]
        try:
            p_oids.append(ObjectId(paper_id))
        except Exception:
            pass
        return self._col.count_documents(
            {"$or": [{"paperId": {"$in": p_oids}}, {"paper_id": {"$in": p_oids}}]}
        )

    def count_by_papers(self, paper_ids: list[str]) -> dict[str, int]:
        if not paper_ids:
            return {}
        p_oids: list[Any] = []
        for pid in paper_ids:
            p_oids.append(pid)
            try:
                p_oids.append(ObjectId(pid))
            except Exception:
                pass

        pipeline = [
            {"$match": {"$or": [{"paperId": {"$in": p_oids}}, {"paper_id": {"$in": p_oids}}]}},
            {"$group": {"_id": {"$ifNull": ["$paperId", "$paper_id"]}, "count": {"$sum": 1}}},
        ]
        results = self._col.aggregate(pipeline)
        return {str(item["_id"]): item["count"] for item in results}

    def create(self, submission: Submission) -> Submission:
        now = datetime.now(timezone.utc)
        doc: dict[str, Any] = {
            "paperId": _to_object_id(submission.paper_id),
            "studentId": _to_object_id(submission.student_id),
            "filePath": submission.file_path,
            "status": submission.status.value,
            "score": submission.score,
            "feedback": submission.feedback,
            "qBreakdown": submission.q_breakdown,
            "evaluationSource": submission.evaluation_source,
            "confidenceScore": submission.confidence_score,
            "reviewFlags": submission.review_flags,
            "overriddenBy": submission.overridden_by,
            "overriddenAt": submission.overridden_at,
            "gradedAt": submission.graded_at,
            "createdAt": now,
            "updatedAt": now,
        }
        res = self._col.insert_one(doc)
        submission.id = str(res.inserted_id)
        submission.created_at = now
        submission.updated_at = now
        return submission

    def update(self, submission: Submission) -> Submission:
        now = datetime.now(timezone.utc)
        update_fields: dict[str, Any] = {
            "status": submission.status.value,
            "score": submission.score,
            "feedback": submission.feedback,
            "qBreakdown": submission.q_breakdown,
            "evaluationSource": submission.evaluation_source,
            "confidenceScore": submission.confidence_score,
            "reviewFlags": submission.review_flags,
            "overriddenBy": submission.overridden_by,
            "overriddenAt": submission.overridden_at,
            "gradedAt": submission.graded_at,
            "updatedAt": now,
        }
        try:
            oid = ObjectId(submission.id)
            self._col.update_one({"$or": [{"_id": oid}, {"_id": submission.id}]}, {"$set": update_fields})
        except Exception:
            self._col.update_one({"_id": submission.id}, {"$set": update_fields})
        submission.updated_at = now
        return submission

    def delete(self, submission_id: str) -> bool:
        try:
            oid = ObjectId(submission_id)
            res = self._col.delete_one({"$or": [{"_id": oid}, {"_id": submission_id}]})
        except Exception:
            res = self._col.delete_one({"_id": submission_id})
        return res.deleted_count > 0

    def delete_by_paper(self, paper_id: str) -> int:
        p_oids = [paper_id]
        try:
            p_oids.append(ObjectId(paper_id))
        except Exception:
            pass
        res = self._col.delete_many(
            {"$or": [{"paperId": {"$in": p_oids}}, {"paper_id": {"$in": p_oids}}]}
        )
        return res.deleted_count

    def delete_by_papers(self, paper_ids: list[str]) -> int:
        if not paper_ids:
            return 0
        p_oids: list[Any] = []
        for pid in paper_ids:
            p_oids.append(pid)
            try:
                p_oids.append(ObjectId(pid))
            except Exception:
                pass
        res = self._col.delete_many(
            {"$or": [{"paperId": {"$in": p_oids}}, {"paper_id": {"$in": p_oids}}]}
        )
        return res.deleted_count


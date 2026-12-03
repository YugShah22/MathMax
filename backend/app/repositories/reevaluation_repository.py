"""
Reevaluation repository — MongoDB access for the reevaluations collection.
Compatible with existing Mongoose documents.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from pymongo.collection import Collection
from pymongo.database import Database

from app.models.reevaluation import Reevaluation, ReevaluationStatus

logger = logging.getLogger(__name__)
COLLECTION = "reevaluations"


def _to_object_id(val: str | ObjectId) -> ObjectId | str:
    if isinstance(val, ObjectId):
        return val
    try:
        return ObjectId(val)
    except Exception:
        return val


def _doc_to_reeval(doc: dict[str, Any]) -> Reevaluation:
    submission_id = doc.get("submissionId") or doc.get("submission_id")
    paper_id = doc.get("paperId") or doc.get("paper_id")
    student_id = doc.get("studentId") or doc.get("student_id")
    raw_status = doc.get("status", "pending")
    try:
        status_enum = ReevaluationStatus(raw_status)
    except Exception:
        status_enum = ReevaluationStatus.PENDING

    raw_q = doc.get("question")
    question_str = str(raw_q) if raw_q is not None else ""

    return Reevaluation(
        id=str(doc["_id"]),
        submission_id=str(submission_id) if submission_id else "",
        paper_id=str(paper_id) if paper_id else "",
        student_id=str(student_id) if student_id else "",
        question=question_str,
        reason=doc.get("reason", ""),
        status=status_enum,
        teacher_note=doc.get("teacherNote") or doc.get("teacher_note"),
        resolved_at=doc.get("resolvedAt") or doc.get("resolved_at"),
        created_at=doc.get("createdAt") or doc.get("created_at") or datetime.now(timezone.utc),
        updated_at=doc.get("updatedAt") or doc.get("updated_at") or datetime.now(timezone.utc),
    )


class ReevaluationRepository:
    def __init__(self, db: Database) -> None:
        self._col: Collection = db[COLLECTION]

    def find_by_id(self, reeval_id: str) -> Reevaluation | None:
        try:
            oid = ObjectId(reeval_id)
            doc = self._col.find_one({"$or": [{"_id": oid}, {"_id": reeval_id}]})
        except Exception:
            doc = self._col.find_one({"_id": reeval_id})
        return _doc_to_reeval(doc) if doc else None

    def find_by_papers(self, paper_ids: list[str]) -> list[Reevaluation]:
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
        return [_doc_to_reeval(doc) for doc in cursor]

    def find_by_submission_and_question(
        self, submission_id: str, question: str, student_id: str
    ) -> Reevaluation | None:
        sub_oids = [submission_id]
        st_oids = [student_id]
        try:
            sub_oids.append(ObjectId(submission_id))
        except Exception:
            pass
        try:
            st_oids.append(ObjectId(student_id))
        except Exception:
            pass

        clean_q = str(question).strip()
        q_candidates: list[Any] = [clean_q]
        if clean_q.isdigit():
            q_candidates.append(int(clean_q))

        query = {
            "$and": [
                {"$or": [{"submissionId": {"$in": sub_oids}}, {"submission_id": {"$in": sub_oids}}]},
                {"question": {"$in": q_candidates}},
                {"$or": [{"studentId": {"$in": st_oids}}, {"student_id": {"$in": st_oids}}]},
            ]
        }
        doc = self._col.find_one(query)
        return _doc_to_reeval(doc) if doc else None

    def create(self, reeval: Reevaluation) -> Reevaluation:
        now = datetime.now(timezone.utc)
        doc: dict[str, Any] = {
            "submissionId": _to_object_id(reeval.submission_id),
            "paperId": _to_object_id(reeval.paper_id),
            "studentId": _to_object_id(reeval.student_id),
            "question": reeval.question,
            "reason": reeval.reason.strip(),
            "status": reeval.status.value,
            "teacherNote": reeval.teacher_note,
            "resolvedAt": reeval.resolved_at,
            "createdAt": now,
            "updatedAt": now,
        }
        res = self._col.insert_one(doc)
        reeval.id = str(res.inserted_id)
        reeval.created_at = now
        reeval.updated_at = now
        return reeval

    def update(self, reeval: Reevaluation) -> Reevaluation:
        now = datetime.now(timezone.utc)
        update_fields: dict[str, Any] = {
            "status": reeval.status.value,
            "teacherNote": reeval.teacher_note,
            "resolvedAt": reeval.resolved_at,
            "updatedAt": now,
        }
        try:
            oid = ObjectId(reeval.id)
            self._col.update_one({"$or": [{"_id": oid}, {"_id": reeval.id}]}, {"$set": update_fields})
        except Exception:
            self._col.update_one({"_id": reeval.id}, {"$set": update_fields})
        reeval.updated_at = now
        return reeval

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


"""
Paper repository — MongoDB access for the papers collection.
Compatible with existing Mongoose documents.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from pymongo.collection import Collection
from pymongo.database import Database

from app.models.paper import Paper

logger = logging.getLogger(__name__)
COLLECTION = "papers"


def _to_object_id(val: str | ObjectId) -> ObjectId | str:
    if isinstance(val, ObjectId):
        return val
    try:
        return ObjectId(val)
    except Exception:
        return val


def _doc_to_paper(doc: dict[str, Any]) -> Paper:
    subject_id = doc.get("subjectId") or doc.get("subject_id")
    teacher_id = doc.get("teacherId") or doc.get("teacher_id")
    return Paper(
        id=str(doc["_id"]),
        subject_id=str(subject_id) if subject_id else "",
        teacher_id=str(teacher_id) if teacher_id else "",
        title=doc.get("title", ""),
        code=doc.get("code", ""),
        deadline=doc.get("deadline"),
        qp_path=doc.get("qpPath") or doc.get("qp_path"),
        solution_path=doc.get("solutionPath") or doc.get("solution_path"),
        created_at=doc.get("createdAt") or doc.get("created_at") or datetime.now(timezone.utc),
        updated_at=doc.get("updatedAt") or doc.get("updated_at") or datetime.now(timezone.utc),
    )


class PaperRepository:
    def __init__(self, db: Database) -> None:
        self._col: Collection = db[COLLECTION]

    def find_by_id(self, paper_id: str) -> Paper | None:
        try:
            oid = ObjectId(paper_id)
            doc = self._col.find_one({"$or": [{"_id": oid}, {"_id": paper_id}]})
        except Exception:
            doc = self._col.find_one({"_id": paper_id})
        return _doc_to_paper(doc) if doc else None

    def find_by_id_and_teacher(self, paper_id: str, teacher_id: str) -> Paper | None:
        t_oids = [teacher_id]
        try:
            t_oids.append(ObjectId(teacher_id))
        except Exception:
            pass

        try:
            p_oid = ObjectId(paper_id)
            query = {
                "$or": [{"_id": p_oid}, {"_id": paper_id}],
                "$and": [{"$or": [{"teacherId": {"$in": t_oids}}, {"teacher_id": {"$in": t_oids}}]}]
            }
        except Exception:
            query = {
                "_id": paper_id,
                "$or": [{"teacherId": {"$in": t_oids}}, {"teacher_id": {"$in": t_oids}}]
            }

        doc = self._col.find_one(query)
        return _doc_to_paper(doc) if doc else None

    def find_by_subject(self, subject_id: str) -> list[Paper]:
        s_oids = [subject_id]
        try:
            s_oids.append(ObjectId(subject_id))
        except Exception:
            pass

        cursor = self._col.find(
            {"$or": [{"subjectId": {"$in": s_oids}}, {"subject_id": {"$in": s_oids}}]}
        ).sort("createdAt", -1)
        return [_doc_to_paper(doc) for doc in cursor]

    def find_by_subjects(self, subject_ids: list[str]) -> list[Paper]:
        if not subject_ids:
            return []
        s_oids: list[Any] = []
        for sid in subject_ids:
            s_oids.append(sid)
            try:
                s_oids.append(ObjectId(sid))
            except Exception:
                pass

        cursor = self._col.find(
            {"$or": [{"subjectId": {"$in": s_oids}}, {"subject_id": {"$in": s_oids}}]}
        ).sort("deadline", 1)
        return [_doc_to_paper(doc) for doc in cursor]

    def find_by_teacher(self, teacher_id: str) -> list[Paper]:
        t_oids = [teacher_id]
        try:
            t_oids.append(ObjectId(teacher_id))
        except Exception:
            pass

        cursor = self._col.find(
            {"$or": [{"teacherId": {"$in": t_oids}}, {"teacher_id": {"$in": t_oids}}]}
        ).sort("createdAt", -1)
        return [_doc_to_paper(doc) for doc in cursor]

    def find_by_code(self, code: str) -> Paper | None:
        doc = self._col.find_one({"code": code.strip().upper()})
        return _doc_to_paper(doc) if doc else None

    def find_by_file_path(self, file_path: str) -> Paper | None:
        doc = self._col.find_one(
            {
                "$or": [
                    {"qpPath": file_path},
                    {"qp_path": file_path},
                    {"solutionPath": file_path},
                    {"solution_path": file_path},
                ]
            }
        )
        return _doc_to_paper(doc) if doc else None

    def count_by_subject(self, subject_id: str) -> int:
        s_oids = [subject_id]
        try:
            s_oids.append(ObjectId(subject_id))
        except Exception:
            pass
        return self._col.count_documents(
            {"$or": [{"subjectId": {"$in": s_oids}}, {"subject_id": {"$in": s_oids}}]}
        )

    def count_by_subjects(self, subject_ids: list[str]) -> dict[str, int]:
        if not subject_ids:
            return {}
        s_oids: list[Any] = []
        for sid in subject_ids:
            s_oids.append(sid)
            try:
                s_oids.append(ObjectId(sid))
            except Exception:
                pass

        pipeline = [
            {"$match": {"$or": [{"subjectId": {"$in": s_oids}}, {"subject_id": {"$in": s_oids}}]}},
            {"$group": {"_id": {"$ifNull": ["$subjectId", "$subject_id"]}, "count": {"$sum": 1}}},
        ]
        results = self._col.aggregate(pipeline)
        return {str(item["_id"]): item["count"] for item in results}

    def create(self, paper: Paper) -> Paper:
        now = datetime.now(timezone.utc)
        doc: dict[str, Any] = {
            "subjectId": _to_object_id(paper.subject_id),
            "teacherId": _to_object_id(paper.teacher_id),
            "title": paper.title.strip(),
            "code": paper.code.strip().upper(),
            "deadline": paper.deadline,
            "qpPath": paper.qp_path,
            "solutionPath": paper.solution_path,
            "createdAt": now,
            "updatedAt": now,
        }
        res = self._col.insert_one(doc)
        paper.id = str(res.inserted_id)
        paper.created_at = now
        paper.updated_at = now
        return paper

    def update(self, paper: Paper) -> Paper:
        now = datetime.now(timezone.utc)
        update_fields: dict[str, Any] = {
            "title": paper.title,
            "deadline": paper.deadline,
            "qpPath": paper.qp_path,
            "solutionPath": paper.solution_path,
            "updatedAt": now,
        }
        try:
            oid = ObjectId(paper.id)
            self._col.update_one({"$or": [{"_id": oid}, {"_id": paper.id}]}, {"$set": update_fields})
        except Exception:
            self._col.update_one({"_id": paper.id}, {"$set": update_fields})
        paper.updated_at = now
        return paper

    def delete(self, paper_id: str) -> bool:
        try:
            oid = ObjectId(paper_id)
            res = self._col.delete_one({"$or": [{"_id": oid}, {"_id": paper_id}]})
        except Exception:
            res = self._col.delete_one({"_id": paper_id})
        return res.deleted_count > 0

    def delete_by_subject(self, subject_id: str) -> int:
        s_oids = [subject_id]
        try:
            s_oids.append(ObjectId(subject_id))
        except Exception:
            pass
        res = self._col.delete_many(
            {"$or": [{"subjectId": {"$in": s_oids}}, {"subject_id": {"$in": s_oids}}]}
        )
        return res.deleted_count


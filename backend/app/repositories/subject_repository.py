"""
Subject repository — MongoDB access for the subjects collection.
Compatible with existing Mongoose documents.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from pymongo.collection import Collection
from pymongo.database import Database

from app.models.subject import Subject

logger = logging.getLogger(__name__)
COLLECTION = "subjects"


def _to_object_id(val: str | ObjectId) -> ObjectId | str:
    if isinstance(val, ObjectId):
        return val
    try:
        return ObjectId(val)
    except Exception:
        return val


def _doc_to_subject(doc: dict[str, Any]) -> Subject:
    teacher_id = doc.get("teacherId") or doc.get("teacher_id")
    return Subject(
        id=str(doc["_id"]),
        name=doc.get("name", ""),
        teacher_id=str(teacher_id) if teacher_id else "",
        color=doc.get("color", "#7c3aed"),
        join_code=doc.get("joinCode") or doc.get("join_code") or "",
        created_at=doc.get("createdAt") or doc.get("created_at") or datetime.now(timezone.utc),
        updated_at=doc.get("updatedAt") or doc.get("updated_at") or datetime.now(timezone.utc),
    )


class SubjectRepository:
    def __init__(self, db: Database) -> None:
        self._col: Collection = db[COLLECTION]

    def find_by_id(self, subject_id: str) -> Subject | None:
        try:
            oid = ObjectId(subject_id)
            doc = self._col.find_one({"$or": [{"_id": oid}, {"_id": subject_id}]})
        except Exception:
            doc = self._col.find_one({"_id": subject_id})
        return _doc_to_subject(doc) if doc else None

    def find_by_id_and_teacher(self, subject_id: str, teacher_id: str) -> Subject | None:
        t_oids = [teacher_id]
        try:
            t_oids.append(ObjectId(teacher_id))
        except Exception:
            pass

        try:
            s_oid = ObjectId(subject_id)
            query = {
                "$or": [{"_id": s_oid}, {"_id": subject_id}],
                "$and": [{"$or": [{"teacherId": {"$in": t_oids}}, {"teacher_id": {"$in": t_oids}}]}]
            }
        except Exception:
            query = {
                "_id": subject_id,
                "$or": [{"teacherId": {"$in": t_oids}}, {"teacher_id": {"$in": t_oids}}]
            }

        doc = self._col.find_one(query)
        return _doc_to_subject(doc) if doc else None

    def find_by_teacher(self, teacher_id: str) -> list[Subject]:
        t_oids = [teacher_id]
        try:
            t_oids.append(ObjectId(teacher_id))
        except Exception:
            pass

        cursor = self._col.find(
            {"$or": [{"teacherId": {"$in": t_oids}}, {"teacher_id": {"$in": t_oids}}]}
        ).sort("createdAt", -1)
        return [_doc_to_subject(doc) for doc in cursor]

    def find_by_join_code(self, join_code: str) -> Subject | None:
        code = join_code.strip().upper()
        doc = self._col.find_one({"$or": [{"joinCode": code}, {"join_code": code}]})
        return _doc_to_subject(doc) if doc else None

    def find_by_ids(self, subject_ids: list[str]) -> list[Subject]:
        if not subject_ids:
            return []
        oids: list[Any] = []
        for sid in subject_ids:
            oids.append(sid)
            try:
                oids.append(ObjectId(sid))
            except Exception:
                pass
        cursor = self._col.find({"_id": {"$in": oids}})
        return [_doc_to_subject(doc) for doc in cursor]

    def create(self, subject: Subject) -> Subject:
        now = datetime.now(timezone.utc)
        doc: dict[str, Any] = {
            "name": subject.name.strip(),
            "color": subject.color,
            "joinCode": subject.join_code,
            "teacherId": _to_object_id(subject.teacher_id),
            "createdAt": now,
            "updatedAt": now,
        }
        res = self._col.insert_one(doc)
        subject.id = str(res.inserted_id)
        subject.created_at = now
        subject.updated_at = now
        return subject

    def update(self, subject: Subject) -> Subject:
        now = datetime.now(timezone.utc)
        update_fields: dict[str, Any] = {
            "name": subject.name,
            "color": subject.color,
            "joinCode": subject.join_code,
            "updatedAt": now,
        }
        try:
            oid = ObjectId(subject.id)
            self._col.update_one({"$or": [{"_id": oid}, {"_id": subject.id}]}, {"$set": update_fields})
        except Exception:
            self._col.update_one({"_id": subject.id}, {"$set": update_fields})
        subject.updated_at = now
        return subject

    def delete(self, subject_id: str) -> bool:
        try:
            oid = ObjectId(subject_id)
            res = self._col.delete_one({"$or": [{"_id": oid}, {"_id": subject_id}]})
        except Exception:
            res = self._col.delete_one({"_id": subject_id})
        return res.deleted_count > 0


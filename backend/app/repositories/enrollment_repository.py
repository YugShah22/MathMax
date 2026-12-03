"""
Enrollment repository — MongoDB access for the enrollments collection.
Compatible with existing Mongoose documents.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from pymongo.collection import Collection
from pymongo.database import Database

from app.models.enrollment import Enrollment, EnrollmentStatus

logger = logging.getLogger(__name__)
COLLECTION = "enrollments"


def _to_object_id(val: str | ObjectId) -> ObjectId | str:
    if isinstance(val, ObjectId):
        return val
    try:
        return ObjectId(val)
    except Exception:
        return val


def _doc_to_enrollment(doc: dict[str, Any]) -> Enrollment:
    subject_id = doc.get("subjectId") or doc.get("subject_id")
    student_id = doc.get("studentId") or doc.get("student_id")
    raw_status = doc.get("status", "pending")
    try:
        status_enum = EnrollmentStatus(raw_status)
    except Exception:
        status_enum = EnrollmentStatus.PENDING

    return Enrollment(
        id=str(doc["_id"]),
        subject_id=str(subject_id) if subject_id else "",
        student_id=str(student_id) if student_id else "",
        status=status_enum,
        resolved_at=doc.get("resolvedAt") or doc.get("resolved_at"),
        created_at=doc.get("createdAt") or doc.get("created_at") or datetime.now(timezone.utc),
        updated_at=doc.get("updatedAt") or doc.get("updated_at") or datetime.now(timezone.utc),
    )


class EnrollmentRepository:
    def __init__(self, db: Database) -> None:
        self._col: Collection = db[COLLECTION]

    def find_by_id(self, enrollment_id: str) -> Enrollment | None:
        try:
            oid = ObjectId(enrollment_id)
            doc = self._col.find_one({"$or": [{"_id": oid}, {"_id": enrollment_id}]})
        except Exception:
            doc = self._col.find_one({"_id": enrollment_id})
        return _doc_to_enrollment(doc) if doc else None

    def find_by_subject(self, subject_id: str) -> list[Enrollment]:
        s_oids = [subject_id]
        try:
            s_oids.append(ObjectId(subject_id))
        except Exception:
            pass

        cursor = self._col.find(
            {"$or": [{"subjectId": {"$in": s_oids}}, {"subject_id": {"$in": s_oids}}]}
        ).sort("createdAt", -1)
        return [_doc_to_enrollment(doc) for doc in cursor]

    def find_by_subjects(self, subject_ids: list[str]) -> list[Enrollment]:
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
        ).sort("createdAt", -1)
        return [_doc_to_enrollment(doc) for doc in cursor]

    def find_by_student(self, student_id: str) -> list[Enrollment]:
        s_oids = [student_id]
        try:
            s_oids.append(ObjectId(student_id))
        except Exception:
            pass

        cursor = self._col.find(
            {"$or": [{"studentId": {"$in": s_oids}}, {"student_id": {"$in": s_oids}}]}
        ).sort("createdAt", -1)
        return [_doc_to_enrollment(doc) for doc in cursor]

    def find_by_subject_and_student(self, subject_id: str, student_id: str) -> Enrollment | None:
        s_oids = [subject_id]
        st_oids = [student_id]
        try:
            s_oids.append(ObjectId(subject_id))
        except Exception:
            pass
        try:
            st_oids.append(ObjectId(student_id))
        except Exception:
            pass

        query = {
            "$and": [
                {"$or": [{"subjectId": {"$in": s_oids}}, {"subject_id": {"$in": s_oids}}]},
                {"$or": [{"studentId": {"$in": st_oids}}, {"student_id": {"$in": st_oids}}]},
            ]
        }
        doc = self._col.find_one(query)
        return _doc_to_enrollment(doc) if doc else None

    def count_by_subjects(self, subject_ids: list[str]) -> tuple[dict[str, int], dict[str, int]]:
        """Returns (enrolled_counts, pending_counts) mapping subject_id -> count."""
        if not subject_ids:
            return {}, {}
        s_oids: list[Any] = []
        for sid in subject_ids:
            s_oids.append(sid)
            try:
                s_oids.append(ObjectId(sid))
            except Exception:
                pass

        pipeline = [
            {"$match": {"$or": [{"subjectId": {"$in": s_oids}}, {"subject_id": {"$in": s_oids}}]}},
            {
                "$group": {
                    "_id": {
                        "subjectId": {"$ifNull": ["$subjectId", "$subject_id"]},
                        "status": "$status",
                    },
                    "count": {"$sum": 1},
                }
            },
        ]
        results = self._col.aggregate(pipeline)
        enrolled_map: dict[str, int] = {}
        pending_map: dict[str, int] = {}

        for item in results:
            sid = str(item["_id"]["subjectId"])
            status = item["_id"]["status"]
            cnt = item["count"]
            if status == "approved":
                enrolled_map[sid] = enrolled_map.get(sid, 0) + cnt
            elif status == "pending":
                pending_map[sid] = pending_map.get(sid, 0) + cnt

        return enrolled_map, pending_map

    def create(self, enrollment: Enrollment) -> Enrollment:
        now = datetime.now(timezone.utc)
        doc: dict[str, Any] = {
            "subjectId": _to_object_id(enrollment.subject_id),
            "studentId": _to_object_id(enrollment.student_id),
            "status": enrollment.status.value,
            "resolvedAt": enrollment.resolved_at,
            "createdAt": now,
            "updatedAt": now,
        }
        res = self._col.insert_one(doc)
        enrollment.id = str(res.inserted_id)
        enrollment.created_at = now
        enrollment.updated_at = now
        return enrollment

    def update(self, enrollment: Enrollment) -> Enrollment:
        now = datetime.now(timezone.utc)
        update_fields: dict[str, Any] = {
            "status": enrollment.status.value,
            "resolvedAt": enrollment.resolved_at,
            "updatedAt": now,
        }
        try:
            oid = ObjectId(enrollment.id)
            self._col.update_one({"$or": [{"_id": oid}, {"_id": enrollment.id}]}, {"$set": update_fields})
        except Exception:
            self._col.update_one({"_id": enrollment.id}, {"$set": update_fields})
        enrollment.updated_at = now
        return enrollment

    def delete(self, enrollment_id: str) -> bool:
        try:
            oid = ObjectId(enrollment_id)
            res = self._col.delete_one({"$or": [{"_id": oid}, {"_id": enrollment_id}]})
        except Exception:
            res = self._col.delete_one({"_id": enrollment_id})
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

    def delete_by_subjects(self, subject_ids: list[str]) -> int:
        if not subject_ids:
            return 0
        s_oids: list[Any] = []
        for sid in subject_ids:
            s_oids.append(sid)
            try:
                s_oids.append(ObjectId(sid))
            except Exception:
                pass
        res = self._col.delete_many(
            {"$or": [{"subjectId": {"$in": s_oids}}, {"subject_id": {"$in": s_oids}}]}
        )
        return res.deleted_count


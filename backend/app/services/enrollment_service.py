"""
Enrollment service — business logic for Enrollments.
Handles join code processing, student list, teacher queue, and approvals.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any
from app.models.enrollment import Enrollment, EnrollmentStatus
from app.repositories.enrollment_repository import EnrollmentRepository
from app.repositories.subject_repository import SubjectRepository
from app.repositories.user_repository import UserRepository
from app.schemas.enrollment import TeacherEnrollmentItem, StudentEnrollmentItem

logger = logging.getLogger(__name__)


class EnrollmentService:
    def __init__(
        self,
        enrollment_repo: EnrollmentRepository,
        subject_repo: SubjectRepository,
        user_repo: UserRepository,
    ) -> None:
        self._enrollment_repo = enrollment_repo
        self._subject_repo = subject_repo
        self._user_repo = user_repo

    def list_enrollments(self, user_id: str, user_role: str) -> list[Any]:
        if user_role == "teacher":
            subjects = self._subject_repo.find_by_teacher(user_id)
            if not subjects:
                return []
            sub_map = {s.id: s for s in subjects}
            subject_ids = list(sub_map.keys())

            enrollments = self._enrollment_repo.find_by_subjects(subject_ids)
            if not enrollments:
                return []

            student_ids = list({e.student_id for e in enrollments})
            students = self._user_repo.find_by_ids(student_ids)
            student_map = {s.id: s for s in students}

            result: list[TeacherEnrollmentItem] = []
            for e in enrollments:
                st = student_map.get(e.student_id)
                if not st:
                    st = self._user_repo.find_by_id(e.student_id)
                    if st:
                        student_map[e.student_id] = st

                sub = sub_map.get(e.subject_id)
                date_str = (
                    e.created_at.strftime("%Y-%m-%d")
                    if isinstance(e.created_at, datetime)
                    else str(e.created_at)[:10]
                )
                result.append(
                    TeacherEnrollmentItem(
                        id=e.id,
                        student=st.name if st else "Unknown",
                        studentEmail=st.email if st else "",
                        subject=sub.name if sub else "Unknown",
                        subjectId=e.subject_id,
                        subjectColor=sub.color if sub else "#7c3aed",
                        status=e.status.value,
                        date=date_str,
                    )
                )
            return result

        else:  # student
            enrollments = self._enrollment_repo.find_by_student(user_id)
            if not enrollments:
                return []

            subject_ids = list({e.subject_id for e in enrollments})
            subjects = self._subject_repo.find_by_ids(subject_ids)
            sub_map = {s.id: s for s in subjects}

            teacher_ids = list({s.teacher_id for s in subjects if s.teacher_id})
            teachers = self._user_repo.find_by_ids(teacher_ids)
            teacher_map = {t.id: t for t in teachers}

            result_student: list[StudentEnrollmentItem] = []
            for e in enrollments:
                sub = sub_map.get(e.subject_id)
                teacher = teacher_map.get(sub.teacher_id) if sub else None
                if sub and not teacher and sub.teacher_id:
                    teacher = self._user_repo.find_by_id(sub.teacher_id)
                    if teacher:
                        teacher_map[sub.teacher_id] = teacher

                date_str = (
                    e.created_at.strftime("%Y-%m-%d")
                    if isinstance(e.created_at, datetime)
                    else str(e.created_at)[:10]
                )
                result_student.append(
                    StudentEnrollmentItem(
                        id=e.id,
                        subject=sub.name if sub else "Unknown",
                        subjectId=e.subject_id,
                        color=sub.color if sub else "#7c3aed",
                        subjectColor=sub.color if sub else "#7c3aed",
                        teacherName=teacher.name if teacher else "Teacher",
                        status=e.status.value,
                        date=date_str,
                    )
                )
            return result_student

    def join_subject(self, student_id: str, join_code: str) -> dict[str, Any]:
        clean_code = join_code.strip().upper()
        if not clean_code:
            raise ValueError("joinCode is required")

        subject = self._subject_repo.find_by_join_code(clean_code)
        if not subject:
            raise LookupError("Invalid join code. Check with your teacher.")

        teacher = self._user_repo.find_by_id(subject.teacher_id) if subject.teacher_id else None
        teacher_name = teacher.name if teacher else "Teacher"

        existing = self._enrollment_repo.find_by_subject_and_student(subject.id, student_id)
        if existing:
            if existing.status == EnrollmentStatus.APPROVED:
                raise FileExistsError("You are already enrolled in this subject")
            if existing.status == EnrollmentStatus.PENDING:
                raise FileExistsError("Join request already submitted and pending approval")
            # If rejected, allow re-requesting by updating to pending
            existing.status = EnrollmentStatus.PENDING
            existing.resolved_at = None
            updated = self._enrollment_repo.update(existing)
            date_str = (
                updated.created_at.strftime("%Y-%m-%d")
                if isinstance(updated.created_at, datetime)
                else str(updated.created_at)[:10]
            )
            return {
                "id": updated.id,
                "subject": subject.name,
                "subjectId": subject.id,
                "color": subject.color,
                "subjectColor": subject.color,
                "teacherName": teacher_name,
                "status": "pending",
                "date": date_str,
            }

        enrollment = Enrollment(
            id="",
            subject_id=subject.id,
            student_id=student_id,
            status=EnrollmentStatus.PENDING,
        )
        created = self._enrollment_repo.create(enrollment)
        date_str = (
            created.created_at.strftime("%Y-%m-%d")
            if isinstance(created.created_at, datetime)
            else str(created.created_at)[:10]
        )
        return {
            "id": created.id,
            "subject": subject.name,
            "subjectId": subject.id,
            "color": subject.color,
            "subjectColor": subject.color,
            "teacherName": teacher_name,
            "status": "pending",
            "date": date_str,
        }

    def resolve_enrollment(self, teacher_id: str, enrollment_id: str, status: str) -> dict[str, Any]:
        if status not in ["approved", "rejected"]:
            raise ValueError('status must be "approved" or "rejected"')

        enrollment = self._enrollment_repo.find_by_id(enrollment_id)
        if not enrollment:
            raise LookupError("Enrollment not found")

        subject = self._subject_repo.find_by_id_and_teacher(enrollment.subject_id, teacher_id)
        if not subject:
            raise PermissionError("Forbidden")

        enrollment.status = EnrollmentStatus(status)
        enrollment.resolved_at = datetime.now(timezone.utc)
        self._enrollment_repo.update(enrollment)

        return {"id": enrollment.id, "status": enrollment.status.value}


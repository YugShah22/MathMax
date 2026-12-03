"""
Reevaluation service — business logic for Reevaluations.
Handles reevaluation requests from students and review queue for teachers.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any
from app.models.reevaluation import Reevaluation, ReevaluationStatus
from app.repositories.reevaluation_repository import ReevaluationRepository
from app.repositories.submission_repository import SubmissionRepository
from app.repositories.paper_repository import PaperRepository
from app.repositories.subject_repository import SubjectRepository
from app.repositories.user_repository import UserRepository
from app.schemas.reevaluation import TeacherReevalItem

logger = logging.getLogger(__name__)


class ReevaluationService:
    def __init__(
        self,
        reeval_repo: ReevaluationRepository,
        submission_repo: SubmissionRepository,
        paper_repo: PaperRepository,
        subject_repo: SubjectRepository,
        user_repo: UserRepository,
    ) -> None:
        self._reeval_repo = reeval_repo
        self._submission_repo = submission_repo
        self._paper_repo = paper_repo
        self._subject_repo = subject_repo
        self._user_repo = user_repo

    def list_teacher_reevaluations(self, teacher_id: str) -> list[TeacherReevalItem]:
        papers = self._paper_repo.find_by_teacher(teacher_id)
        if not papers:
            return []
        paper_map = {p.id: p for p in papers}
        paper_ids = list(paper_map.keys())

        reevals = self._reeval_repo.find_by_papers(paper_ids)
        if not reevals:
            return []

        student_ids = list({r.student_id for r in reevals})
        students = self._user_repo.find_by_ids(student_ids)
        student_map = {s.id: s for s in students}

        subject_ids = list({p.subject_id for p in papers if p.subject_id})
        subjects = self._subject_repo.find_by_ids(subject_ids)
        sub_map = {s.id: s for s in subjects}

        result: list[TeacherReevalItem] = []
        for r in reevals:
            st = student_map.get(r.student_id)
            if not st:
                st = self._user_repo.find_by_id(r.student_id)
                if st:
                    student_map[r.student_id] = st

            paper = paper_map.get(r.paper_id)
            sub = sub_map.get(paper.subject_id) if paper else None
            date_str = (
                r.created_at.strftime("%Y-%m-%d")
                if isinstance(r.created_at, datetime)
                else str(r.created_at)[:10]
            )

            result.append(
                TeacherReevalItem(
                    id=r.id,
                    student=st.name if st else "Unknown",
                    studentEmail=st.email if st else "",
                    paper=paper.title if paper else "",
                    paperCode=paper.code if paper else "",
                    subject=sub.name if sub else "Unknown",
                    question=r.question,
                    reason=r.reason,
                    status=r.status.value,
                    teacherNote=r.teacher_note,
                    date=date_str,
                )
            )
        return result

    def request_reevaluation(
        self, student_id: str, submission_id: str, question: str, reason: str
    ) -> dict[str, Any]:
        clean_question = question.strip()
        clean_reason = reason.strip()
        if not submission_id or not clean_question or not clean_reason:
            raise ValueError("submissionId, question, and reason are required")

        submission = self._submission_repo.find_by_id(submission_id)
        if not submission or submission.student_id != student_id:
            raise LookupError("Submission not found")

        existing = self._reeval_repo.find_by_submission_and_question(submission_id, clean_question, student_id)
        if existing:
            raise FileExistsError("Re-evaluation already requested for this question")

        reeval = Reevaluation(
            id="",
            submission_id=submission_id,
            paper_id=submission.paper_id,
            student_id=student_id,
            question=clean_question,
            reason=clean_reason,
            status=ReevaluationStatus.PENDING,
        )
        created = self._reeval_repo.create(reeval)
        return {
            "id": created.id,
            "question": created.question,
            "reason": created.reason,
            "status": created.status.value,
        }

    def resolve_reevaluation(
        self, teacher_id: str, reeval_id: str, status: str, teacher_note: str | None = None
    ) -> dict[str, Any]:
        if status not in ["approved", "rejected"]:
            raise ValueError('status must be "approved" or "rejected"')

        reeval = self._reeval_repo.find_by_id(reeval_id)
        if not reeval:
            raise LookupError("Re-evaluation not found")

        paper = self._paper_repo.find_by_id_and_teacher(reeval.paper_id, teacher_id)
        if not paper:
            raise PermissionError("Forbidden")

        reeval.status = ReevaluationStatus(status)
        reeval.teacher_note = teacher_note
        reeval.resolved_at = datetime.now(timezone.utc)
        self._reeval_repo.update(reeval)

        return {
            "id": reeval.id,
            "status": reeval.status.value,
            "teacherNote": reeval.teacher_note,
        }


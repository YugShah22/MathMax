"""
Submission service — business logic for Submissions.
Handles submission creation, automated mock grading, deadline verification,
marks override, and authorization.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from app.models.submission import Submission, SubmissionStatus
from app.repositories.submission_repository import SubmissionRepository
from app.repositories.paper_repository import PaperRepository
from app.repositories.user_repository import UserRepository
from app.schemas.submission import (
    SubmissionListItem,
    SubmissionDetailItem,
    QuestionBreakdownItemSchema,
)
from app.utils.mock_grader import grade_submission

logger = logging.getLogger(__name__)


class SubmissionService:
    def __init__(
        self,
        submission_repo: SubmissionRepository,
        paper_repo: PaperRepository,
        user_repo: UserRepository,
    ) -> None:
        self._submission_repo = submission_repo
        self._paper_repo = paper_repo
        self._user_repo = user_repo

    def list_submissions_for_paper(self, teacher_id: str, paper_id: str) -> list[SubmissionListItem]:
        paper = self._paper_repo.find_by_id_and_teacher(paper_id, teacher_id)
        if not paper:
            raise LookupError("Paper not found or forbidden")

        submissions = self._submission_repo.find_by_paper(paper_id)
        if not submissions:
            return []

        student_ids = list({s.student_id for s in submissions})
        students = self._user_repo.find_by_ids(student_ids) if hasattr(self._user_repo, "find_by_ids") else []
        student_map = {s.id: s for s in students}

        result: list[SubmissionListItem] = []
        for s in submissions:
            st = student_map.get(s.student_id)
            if not st:
                st = self._user_repo.find_by_id(s.student_id)
                if st:
                    student_map[s.student_id] = st

            result.append(
                SubmissionListItem(
                    id=s.id,
                    student=st.name if st else "Unknown",
                    studentEmail=st.email if st else "",
                    score=s.score,
                    status=s.status.value,
                    feedback=s.feedback,
                    submittedAt=s.created_at.isoformat() if isinstance(s.created_at, datetime) else str(s.created_at),
                    gradedAt=s.graded_at.isoformat() if isinstance(s.graded_at, datetime) else str(s.graded_at) if s.graded_at else None,
                    filePath=s.file_path,
                    qBreakdown=[QuestionBreakdownItemSchema(got=q["got"], full=q["full"]) for q in s.q_breakdown],
                )
            )
        return result

    def submit_paper(self, student_id: str, paper_id: str, file_path: str) -> Submission:
        paper = self._paper_repo.find_by_id(paper_id)
        if not paper:
            raise LookupError("Paper not found")

        # Deadline check (when paper has a deadline)
        now = datetime.now(timezone.utc)
        if paper.deadline is not None:
            dl = paper.deadline if paper.deadline.tzinfo else paper.deadline.replace(tzinfo=timezone.utc)
            if now > dl:
                raise ValueError("Submission deadline has passed")

        # Duplicate check
        existing = self._submission_repo.find_by_paper_and_student(paper_id, student_id)
        if existing:
            raise FileExistsError("You have already submitted for this paper")

        # Mock grading
        graded = grade_submission(file_path, paper.title)

        submission = Submission(
            id="",
            paper_id=paper_id,
            student_id=student_id,
            file_path=file_path,
            status=SubmissionStatus.GRADED,
            score=graded["score"],
            feedback=graded["feedback"],
            q_breakdown=graded["qBreakdown"],
            graded_at=now,
        )
        return self._submission_repo.create(submission)

    def get_submission_detail(self, user_id: str, user_role: str, submission_id: str) -> SubmissionDetailItem:
        submission = self._submission_repo.find_by_id(submission_id)
        if not submission:
            raise LookupError("Submission not found")

        paper = self._paper_repo.find_by_id(submission.paper_id)
        if not paper:
            raise LookupError("Paper not found")

        if user_role == "teacher" and paper.teacher_id != user_id:
            raise PermissionError("Forbidden")
        if user_role == "student" and submission.student_id != user_id:
            raise PermissionError("Forbidden")

        student = self._user_repo.find_by_id(submission.student_id)

        return SubmissionDetailItem(
            id=submission.id,
            student=student.name if student else "Unknown",
            studentEmail=student.email if student else "",
            paper=paper.title,
            paperCode=paper.code,
            score=submission.score,
            feedback=submission.feedback,
            qBreakdown=[QuestionBreakdownItemSchema(got=q["got"], full=q["full"]) for q in submission.q_breakdown],
            status=submission.status.value,
            filePath=submission.file_path,
            submittedAt=submission.created_at.isoformat() if isinstance(submission.created_at, datetime) else str(submission.created_at),
            gradedAt=submission.graded_at.isoformat() if isinstance(submission.graded_at, datetime) else str(submission.graded_at) if submission.graded_at else None,
        )

    def update_marks(
        self, teacher_id: str, submission_id: str, q_breakdown: list[QuestionBreakdownItemSchema]
    ) -> Submission:
        submission = self._submission_repo.find_by_id(submission_id)
        if not submission:
            raise LookupError("Submission not found")

        paper = self._paper_repo.find_by_id_and_teacher(submission.paper_id, teacher_id)
        if not paper:
            raise PermissionError("Forbidden")

        if not q_breakdown:
            raise ValueError("qBreakdown must be a non-empty array")

        total = sum(q.got for q in q_breakdown)
        score = round((total / (len(q_breakdown) * 10)) * 100)

        submission.q_breakdown = [{"got": q.got, "full": q.full} for q in q_breakdown]
        submission.score = score
        return self._submission_repo.update(submission)


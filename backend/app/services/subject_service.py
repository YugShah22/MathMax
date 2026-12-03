"""
Subject service — business logic for Subjects.
Handles CRUD, auto-join-code generation, and cascading deletion.
"""
from __future__ import annotations

import logging
from app.models.subject import Subject
from app.repositories.subject_repository import SubjectRepository
from app.repositories.paper_repository import PaperRepository
from app.repositories.submission_repository import SubmissionRepository
from app.repositories.enrollment_repository import EnrollmentRepository
from app.repositories.reevaluation_repository import ReevaluationRepository
from app.schemas.subject import SubjectWithCounts
from app.utils.code_gen import generate_join_code
from app.utils.storage import delete_academic_file

logger = logging.getLogger(__name__)


class SubjectService:
    def __init__(
        self,
        subject_repo: SubjectRepository,
        paper_repo: PaperRepository,
        submission_repo: SubmissionRepository,
        enrollment_repo: EnrollmentRepository,
        reeval_repo: ReevaluationRepository,
    ) -> None:
        self._subject_repo = subject_repo
        self._paper_repo = paper_repo
        self._submission_repo = submission_repo
        self._enrollment_repo = enrollment_repo
        self._reeval_repo = reeval_repo

    def list_teacher_subjects(self, teacher_id: str) -> list[SubjectWithCounts]:
        subjects = self._subject_repo.find_by_teacher(teacher_id)
        if not subjects:
            return []

        # Auto-generate join code if missing (matches legacy behavior)
        for s in subjects:
            if not s.join_code:
                for _ in range(10):
                    cand = generate_join_code(s.name)
                    if not self._subject_repo.find_by_join_code(cand):
                        s.join_code = cand
                        self._subject_repo.update(s)
                        break

        subject_ids = [s.id for s in subjects]
        paper_counts = self._paper_repo.count_by_subjects(subject_ids)
        enrolled_counts, pending_counts = self._enrollment_repo.count_by_subjects(subject_ids)

        result: list[SubjectWithCounts] = []
        for s in subjects:
            result.append(
                SubjectWithCounts(
                    id=s.id,
                    name=s.name,
                    color=s.color,
                    joinCode=s.join_code,
                    paperCount=paper_counts.get(s.id, 0),
                    enrolledCount=enrolled_counts.get(s.id, 0),
                    pendingCount=pending_counts.get(s.id, 0),
                )
            )
        return result

    def create_subject(self, teacher_id: str, name: str, color: str = "#7c3aed") -> Subject:
        clean_name = name.strip()
        if not clean_name:
            raise ValueError("name is required")

        join_code = ""
        for _ in range(10):
            cand = generate_join_code(clean_name)
            if not self._subject_repo.find_by_join_code(cand):
                join_code = cand
                break

        if not join_code:
            join_code = generate_join_code(clean_name)

        subject = Subject(
            id="",
            name=clean_name,
            teacher_id=teacher_id,
            color=color or "#7c3aed",
            join_code=join_code,
        )
        return self._subject_repo.create(subject)

    def update_subject(
        self, teacher_id: str, subject_id: str, name: str | None = None, color: str | None = None
    ) -> Subject:
        subject = self._subject_repo.find_by_id_and_teacher(subject_id, teacher_id)
        if not subject:
            raise LookupError("Subject not found or forbidden")

        if name is not None:
            clean_name = name.strip()
            if not clean_name:
                raise ValueError("name cannot be empty")
            subject.name = clean_name
        if color is not None:
            subject.color = color

        return self._subject_repo.update(subject)

    def delete_subject(self, teacher_id: str, subject_id: str) -> dict:
        subject = self._subject_repo.find_by_id_and_teacher(subject_id, teacher_id)
        if not subject:
            raise LookupError("Subject not found or forbidden")

        papers = self._paper_repo.find_by_subject(subject_id)
        paper_ids = [p.id for p in papers]
        subs = self._submission_repo.find_by_papers(paper_ids)
        file_paths: list[str | None] = []
        for p in papers:
            file_paths.extend([p.qp_path, p.solution_path])
        for s in subs:
            file_paths.append(s.file_path)

        deleted_subs = self._submission_repo.delete_by_papers(paper_ids)
        self._reeval_repo.delete_by_papers(paper_ids)
        deleted_enrs = self._enrollment_repo.delete_by_subject(subject_id)
        self._paper_repo.delete_by_subject(subject_id)
        self._subject_repo.delete(subject_id)

        for fp in file_paths:
            delete_academic_file(fp)

        return {
            "ok": True,
            "deletedPapers": len(papers),
            "deletedSubmissions": deleted_subs,
            "deletedEnrollments": deleted_enrs,
        }


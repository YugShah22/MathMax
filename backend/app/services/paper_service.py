"""
Paper service — business logic for Papers.
Handles CRUD, code generation, cascading deletion, file cleanup, and student deadlines.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from app.models.paper import Paper
from app.repositories.paper_repository import PaperRepository
from app.repositories.subject_repository import SubjectRepository
from app.repositories.submission_repository import SubmissionRepository
from app.repositories.enrollment_repository import EnrollmentRepository
from app.repositories.reevaluation_repository import ReevaluationRepository
from app.schemas.paper import PaperWithSubmissions, PaperDeadlineItem, PaperLookupItem
from app.utils.code_gen import generate_code
from app.utils.storage import delete_academic_file, validate_academic_attachment

logger = logging.getLogger(__name__)


def _parse_deadline(val: str | datetime | None) -> datetime | None:
    if val is None:
        return None
    if isinstance(val, datetime):
        return val if val.tzinfo else val.replace(tzinfo=timezone.utc)
    clean_val = val.strip()
    if not clean_val:
        return None
    clean_val = clean_val.replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(clean_val)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except Exception:
        raise ValueError("Invalid deadline format")


def format_deadline_iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    return dt.isoformat() if isinstance(dt, datetime) else str(dt)


def format_date_ymd(dt: datetime | None) -> str:
    if dt is None:
        return ""
    return dt.strftime("%Y-%m-%d") if isinstance(dt, datetime) else str(dt)[:10]


class PaperService:
    def __init__(
        self,
        paper_repo: PaperRepository,
        subject_repo: SubjectRepository,
        submission_repo: SubmissionRepository,
        enrollment_repo: EnrollmentRepository,
        reeval_repo: ReevaluationRepository,
    ) -> None:
        self._paper_repo = paper_repo
        self._subject_repo = subject_repo
        self._submission_repo = submission_repo
        self._enrollment_repo = enrollment_repo
        self._reeval_repo = reeval_repo

    def list_papers_by_subject(self, teacher_id: str, subject_id: str) -> list[PaperWithSubmissions]:
        subject = self._subject_repo.find_by_id_and_teacher(subject_id, teacher_id)
        if not subject:
            raise LookupError("Subject not found or forbidden")

        papers = self._paper_repo.find_by_subject(subject_id)
        if not papers:
            return []

        paper_ids = [p.id for p in papers]
        sub_counts = self._submission_repo.count_by_papers(paper_ids)

        return [
            PaperWithSubmissions(
                id=p.id,
                title=p.title,
                code=p.code,
                deadline=format_deadline_iso(p.deadline),
                date=format_date_ymd(p.created_at),
                submissionCount=sub_counts.get(p.id, 0),
                qpPath=p.qp_path,
                solutionPath=p.solution_path,
            )
            for p in papers
        ]

    def create_paper(
        self,
        teacher_id: str,
        subject_id: str,
        title: str,
        deadline: str | None = None,
        qp_path: str | None = None,
        solution_path: str | None = None,
    ) -> Paper:
        clean_title = title.strip()
        if not clean_title:
            raise ValueError("title is required")

        subject = self._subject_repo.find_by_id_and_teacher(subject_id, teacher_id)
        if not subject:
            raise LookupError("Subject not found or forbidden")

        dl = _parse_deadline(deadline)
        count = self._paper_repo.count_by_subject(subject_id)
        seq = count + 1

        code = generate_code(subject.name, clean_title, seq)
        while self._paper_repo.find_by_code(code) is not None:
            seq += 1
            code = generate_code(subject.name, clean_title, seq)

        paper = Paper(
            id="",
            subject_id=subject_id,
            teacher_id=teacher_id,
            title=clean_title,
            code=code,
            deadline=dl,
            qp_path=qp_path,
            solution_path=solution_path,
        )
        return self._paper_repo.create(paper)

    def update_paper(
        self,
        teacher_id: str,
        paper_id: str,
        title: str | None = None,
        deadline: str | None = None,
        deadline_provided: bool = False,
        qp_path: str | None = None,
        solution_path: str | None = None,
    ) -> Paper:
        paper = self._paper_repo.find_by_id_and_teacher(paper_id, teacher_id)
        if not paper:
            raise LookupError("Paper not found or forbidden")

        if title is not None:
            clean_title = title.strip()
            if not clean_title:
                raise ValueError("title cannot be empty")
            paper.title = clean_title

        if deadline_provided:
            paper.deadline = _parse_deadline(deadline)
        elif deadline is not None:
            paper.deadline = _parse_deadline(deadline)

        if qp_path != paper.qp_path:
            validate_academic_attachment(qp_path, "qp", teacher_id)
        if solution_path != paper.solution_path:
            validate_academic_attachment(solution_path, "solution", teacher_id)

        if qp_path is not None:
            if paper.qp_path and paper.qp_path != qp_path:
                delete_academic_file(paper.qp_path)
            paper.qp_path = qp_path

        if solution_path is not None:
            if paper.solution_path and paper.solution_path != solution_path:
                delete_academic_file(paper.solution_path)
            paper.solution_path = solution_path

        return self._paper_repo.update(paper)

    def delete_paper(self, teacher_id: str, paper_id: str) -> dict:
        paper = self._paper_repo.find_by_id_and_teacher(paper_id, teacher_id)
        if not paper:
            raise LookupError("Paper not found or forbidden")

        subs = self._submission_repo.find_by_paper(paper_id)
        file_paths: list[str | None] = [paper.qp_path, paper.solution_path]
        file_paths.extend(s.file_path for s in subs)

        deleted_subs = self._submission_repo.delete_by_paper(paper_id)
        self._reeval_repo.delete_by_papers([paper_id])
        self._paper_repo.delete(paper_id)

        for fp in file_paths:
            delete_academic_file(fp)

        return {"ok": True, "deletedSubmissions": deleted_subs}

    def list_deadlines_for_student(self, student_id: str) -> list[PaperDeadlineItem]:
        enrollments = self._enrollment_repo.find_by_student(student_id)
        approved_subject_ids = [e.subject_id for e in enrollments if e.status.value == "approved"]
        if not approved_subject_ids:
            return []

        subjects = self._subject_repo.find_by_ids(approved_subject_ids)
        sub_map = {s.id: s for s in subjects}

        papers = self._paper_repo.find_by_subjects(approved_subject_ids)
        if not papers:
            return []

        paper_ids = [p.id for p in papers]
        student_submissions = self._submission_repo.find_by_student(student_id)
        sub_by_paper = {s.paper_id: s for s in student_submissions if s.paper_id in paper_ids}

        result: list[PaperDeadlineItem] = []
        for p in papers:
            s_obj = sub_map.get(p.subject_id)
            sub = sub_by_paper.get(p.id)
            sub_status = sub.status.value if sub else None
            sub_date = format_date_ymd(sub.graded_at or sub.created_at) if sub else None

            result.append(
                PaperDeadlineItem(
                    id=p.id,
                    subjectId=p.subject_id,
                    title=p.title,
                    subject=s_obj.name if s_obj else "Unknown",
                    subjectColor=s_obj.color if s_obj else "#7c3aed",
                    code=p.code,
                    deadline=format_deadline_iso(p.deadline),
                    qpPath=p.qp_path,
                    submitted=sub is not None,
                    submissionId=sub.id if sub else None,
                    submissionStatus=sub_status,
                    score=sub.score if sub else None,
                    status=sub_status,
                    evaluationSource=sub.evaluation_source if sub else None,
                    feedback=sub.feedback if sub else None,
                    qBreakdown=sub.q_breakdown if sub else [],
                    date=sub_date,
                )
            )
        return result

    def lookup_paper_by_code(self, code: str) -> PaperLookupItem:
        paper = self._paper_repo.find_by_code(code)
        if not paper:
            raise LookupError("Paper not found")

        subject = self._subject_repo.find_by_id(paper.subject_id)
        return PaperLookupItem(
            id=paper.id,
            title=paper.title,
            subject=subject.name if subject else "Unknown",
            subjectColor=subject.color if subject else "#7c3aed",
            code=paper.code,
            deadline=format_deadline_iso(paper.deadline),
            qpPath=paper.qp_path,
        )

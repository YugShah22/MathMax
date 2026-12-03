"""
In-memory mock repositories for Academic API tests.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from app.models.subject import Subject
from app.models.paper import Paper
from app.models.submission import Submission, SubmissionStatus
from app.models.enrollment import Enrollment, EnrollmentStatus
from app.models.reevaluation import Reevaluation, ReevaluationStatus


def _id() -> str:
    return uuid.uuid4().hex[:24]


class MockSubjectRepository:
    def __init__(self) -> None:
        self._store: dict[str, Subject] = {}

    def find_by_id(self, subject_id: str) -> Subject | None:
        return self._store.get(subject_id)

    def find_by_id_and_teacher(self, subject_id: str, teacher_id: str) -> Subject | None:
        s = self._store.get(subject_id)
        return s if s and s.teacher_id == teacher_id else None

    def find_by_teacher(self, teacher_id: str) -> list[Subject]:
        return [s for s in self._store.values() if s.teacher_id == teacher_id]

    def find_by_join_code(self, join_code: str) -> Subject | None:
        code = join_code.strip().upper()
        return next((s for s in self._store.values() if s.join_code == code), None)

    def find_by_ids(self, subject_ids: list[str]) -> list[Subject]:
        return [self._store[sid] for sid in subject_ids if sid in self._store]

    def create(self, subject: Subject) -> Subject:
        if not subject.id:
            subject.id = _id()
        self._store[subject.id] = subject
        return subject

    def update(self, subject: Subject) -> Subject:
        self._store[subject.id] = subject
        return subject

    def delete(self, subject_id: str) -> bool:
        if subject_id in self._store:
            del self._store[subject_id]
            return True
        return False


class MockPaperRepository:
    def __init__(self) -> None:
        self._store: dict[str, Paper] = {}

    def find_by_id(self, paper_id: str) -> Paper | None:
        return self._store.get(paper_id)

    def find_by_id_and_teacher(self, paper_id: str, teacher_id: str) -> Paper | None:
        p = self._store.get(paper_id)
        return p if p and p.teacher_id == teacher_id else None

    def find_by_subject(self, subject_id: str) -> list[Paper]:
        return [p for p in self._store.values() if p.subject_id == subject_id]

    def find_by_subjects(self, subject_ids: list[str]) -> list[Paper]:
        return [p for p in self._store.values() if p.subject_id in subject_ids]

    def find_by_teacher(self, teacher_id: str) -> list[Paper]:
        return [p for p in self._store.values() if p.teacher_id == teacher_id]

    def find_by_code(self, code: str) -> Paper | None:
        c = code.strip().upper()
        return next((p for p in self._store.values() if p.code == c), None)

    def find_by_file_path(self, file_path: str) -> Paper | None:
        return next(
            (p for p in self._store.values() if p.qp_path == file_path or p.solution_path == file_path),
            None,
        )

    def count_by_subject(self, subject_id: str) -> int:
        return len([p for p in self._store.values() if p.subject_id == subject_id])

    def count_by_subjects(self, subject_ids: list[str]) -> dict[str, int]:
        counts: dict[str, int] = {}
        for p in self._store.values():
            if p.subject_id in subject_ids:
                counts[p.subject_id] = counts.get(p.subject_id, 0) + 1
        return counts

    def create(self, paper: Paper) -> Paper:
        if not paper.id:
            paper.id = _id()
        self._store[paper.id] = paper
        return paper

    def update(self, paper: Paper) -> Paper:
        self._store[paper.id] = paper
        return paper

    def delete(self, paper_id: str) -> bool:
        if paper_id in self._store:
            del self._store[paper_id]
            return True
        return False

    def delete_by_subject(self, subject_id: str) -> int:
        to_del = [pid for pid, p in self._store.items() if p.subject_id == subject_id]
        for pid in to_del:
            del self._store[pid]
        return len(to_del)


class MockSubmissionRepository:
    def __init__(self) -> None:
        self._store: dict[str, Submission] = {}

    def find_by_id(self, submission_id: str) -> Submission | None:
        return self._store.get(submission_id)

    def find_by_paper(self, paper_id: str) -> list[Submission]:
        return [s for s in self._store.values() if s.paper_id == paper_id]

    def find_by_file_path(self, file_path: str) -> Submission | None:
        return next((s for s in self._store.values() if s.file_path == file_path), None)

    def find_by_papers(self, paper_ids: list[str]) -> list[Submission]:
        return [s for s in self._store.values() if s.paper_id in paper_ids]

    def find_by_paper_and_student(self, paper_id: str, student_id: str) -> Submission | None:
        return next(
            (s for s in self._store.values() if s.paper_id == paper_id and s.student_id == student_id),
            None,
        )

    def find_by_student(self, student_id: str, status: str | None = None) -> list[Submission]:
        items = [s for s in self._store.values() if s.student_id == student_id]
        if status:
            items = [s for s in items if s.status.value == status or s.status == status]
        return items

    def count_by_paper(self, paper_id: str) -> int:
        return len([s for s in self._store.values() if s.paper_id == paper_id])

    def count_by_papers(self, paper_ids: list[str]) -> dict[str, int]:
        counts: dict[str, int] = {}
        for s in self._store.values():
            if s.paper_id in paper_ids:
                counts[s.paper_id] = counts.get(s.paper_id, 0) + 1
        return counts

    def create(self, submission: Submission) -> Submission:
        if not submission.id:
            submission.id = _id()
        self._store[submission.id] = submission
        return submission

    def update(self, submission: Submission) -> Submission:
        self._store[submission.id] = submission
        return submission

    def delete(self, submission_id: str) -> bool:
        if submission_id in self._store:
            del self._store[submission_id]
            return True
        return False

    def delete_by_paper(self, paper_id: str) -> int:
        to_del = [sid for sid, s in self._store.items() if s.paper_id == paper_id]
        for sid in to_del:
            del self._store[sid]
        return len(to_del)

    def delete_by_papers(self, paper_ids: list[str]) -> int:
        to_del = [sid for sid, s in self._store.items() if s.paper_id in paper_ids]
        for sid in to_del:
            del self._store[sid]
        return len(to_del)


class MockEnrollmentRepository:
    def __init__(self) -> None:
        self._store: dict[str, Enrollment] = {}

    def find_by_id(self, enrollment_id: str) -> Enrollment | None:
        return self._store.get(enrollment_id)

    def find_by_subject(self, subject_id: str) -> list[Enrollment]:
        return [e for e in self._store.values() if e.subject_id == subject_id]

    def find_by_subjects(self, subject_ids: list[str]) -> list[Enrollment]:
        return [e for e in self._store.values() if e.subject_id in subject_ids]

    def find_by_student(self, student_id: str) -> list[Enrollment]:
        return [e for e in self._store.values() if e.student_id == student_id]

    def find_by_subject_and_student(self, subject_id: str, student_id: str) -> Enrollment | None:
        return next(
            (e for e in self._store.values() if e.subject_id == subject_id and e.student_id == student_id),
            None,
        )

    def count_by_subjects(self, subject_ids: list[str]) -> tuple[dict[str, int], dict[str, int]]:
        enrolled: dict[str, int] = {}
        pending: dict[str, int] = {}
        for e in self._store.values():
            if e.subject_id in subject_ids:
                if e.status == EnrollmentStatus.APPROVED:
                    enrolled[e.subject_id] = enrolled.get(e.subject_id, 0) + 1
                elif e.status == EnrollmentStatus.PENDING:
                    pending[e.subject_id] = pending.get(e.subject_id, 0) + 1
        return enrolled, pending

    def create(self, enrollment: Enrollment) -> Enrollment:
        if not enrollment.id:
            enrollment.id = _id()
        self._store[enrollment.id] = enrollment
        return enrollment

    def update(self, enrollment: Enrollment) -> Enrollment:
        self._store[enrollment.id] = enrollment
        return enrollment

    def delete(self, enrollment_id: str) -> bool:
        if enrollment_id in self._store:
            del self._store[enrollment_id]
            return True
        return False

    def delete_by_subject(self, subject_id: str) -> int:
        to_del = [eid for eid, e in self._store.items() if e.subject_id == subject_id]
        for eid in to_del:
            del self._store[eid]
        return len(to_del)

    def delete_by_subjects(self, subject_ids: list[str]) -> int:
        to_del = [eid for eid, e in self._store.items() if e.subject_id in subject_ids]
        for eid in to_del:
            del self._store[eid]
        return len(to_del)


class MockReevaluationRepository:
    def __init__(self) -> None:
        self._store: dict[str, Reevaluation] = {}

    def find_by_id(self, reeval_id: str) -> Reevaluation | None:
        return self._store.get(reeval_id)

    def find_by_papers(self, paper_ids: list[str]) -> list[Reevaluation]:
        return [r for r in self._store.values() if r.paper_id in paper_ids]

    def find_by_submission_and_question(
        self, submission_id: str, question: str, student_id: str
    ) -> Reevaluation | None:
        clean_q = str(question).strip()
        return next(
            (
                r for r in self._store.values()
                if r.submission_id == submission_id and str(r.question).strip() == clean_q and r.student_id == student_id
            ),
            None,
        )

    def create(self, reeval: Reevaluation) -> Reevaluation:
        if not reeval.id:
            reeval.id = _id()
        self._store[reeval.id] = reeval
        return reeval

    def update(self, reeval: Reevaluation) -> Reevaluation:
        self._store[reeval.id] = reeval
        return reeval

    def delete_by_papers(self, paper_ids: list[str]) -> int:
        to_del = [rid for rid, r in self._store.items() if r.paper_id in paper_ids]
        for rid in to_del:
            del self._store[rid]
        return len(to_del)


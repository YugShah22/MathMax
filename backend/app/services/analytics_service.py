"""
Analytics service — business logic for paper analytics, student result stats,
student graded results, and CSV generation.
"""
from __future__ import annotations

import csv
import io
import logging
from datetime import datetime
from app.repositories.submission_repository import SubmissionRepository
from app.repositories.paper_repository import PaperRepository
from app.repositories.subject_repository import SubjectRepository
from app.repositories.user_repository import UserRepository
from app.schemas.analytics import (
    AnalyticsResponse,
    AnalyticsStudentItem,
    StudentResultItem,
    StudentStatsResponse,
    ScoreTrendItem,
    SubjectScoreItem,
)

logger = logging.getLogger(__name__)


class AnalyticsService:
    def __init__(
        self,
        submission_repo: SubmissionRepository,
        paper_repo: PaperRepository,
        subject_repo: SubjectRepository,
        user_repo: UserRepository,
    ) -> None:
        self._submission_repo = submission_repo
        self._paper_repo = paper_repo
        self._subject_repo = subject_repo
        self._user_repo = user_repo

    def get_paper_analytics(self, teacher_id: str, paper_id: str) -> AnalyticsResponse:
        paper = self._paper_repo.find_by_id_and_teacher(paper_id, teacher_id)
        if not paper:
            raise LookupError("Paper not found or forbidden")

        subs = [
            s for s in self._submission_repo.find_by_paper(paper_id)
            if s.status.value == "graded"
        ]

        if not subs:
            return AnalyticsResponse(
                totalSubmissions=0,
                avg=0.0,
                passRate=0.0,
                highest=0.0,
                lowest=0.0,
                scores=[],
                students=[],
            )

        student_ids = list({s.student_id for s in subs})
        students = self._user_repo.find_by_ids(student_ids)
        student_map = {s.id: s for s in students}

        scores = [s.score if s.score is not None else 0.0 for s in subs]
        avg = round(sum(scores) / len(scores))
        pass_rate = round((len([s for s in scores if s >= 40]) / len(scores)) * 100)
        highest = max(scores)
        lowest = min(scores)

        ranked = []
        for s in subs:
            st = student_map.get(s.student_id)
            ranked.append({
                "name": st.name if st else "Unknown",
                "email": st.email if st else "",
                "score": s.score if s.score is not None else 0.0,
            })
        ranked.sort(key=lambda x: x["score"], reverse=True)
        student_items = [
            AnalyticsStudentItem(name=r["name"], email=r["email"], score=r["score"], rank=idx + 1)
            for idx, r in enumerate(ranked)
        ]

        return AnalyticsResponse(
            totalSubmissions=len(scores),
            avg=avg,
            passRate=pass_rate,
            highest=highest,
            lowest=lowest,
            scores=scores,
            students=student_items,
        )

    def get_student_results(self, student_id: str) -> list[StudentResultItem]:
        subs = self._submission_repo.find_by_student(student_id, status="graded")
        if not subs:
            return []

        paper_ids = list({s.paper_id for s in subs})
        papers = [self._paper_repo.find_by_id(pid) for pid in paper_ids]
        paper_map = {p.id: p for p in papers if p}

        subject_ids = list({p.subject_id for p in paper_map.values() if p.subject_id})
        subjects = self._subject_repo.find_by_ids(subject_ids)
        sub_map = {s.id: s for s in subjects}

        results: list[StudentResultItem] = []
        for s in subs:
            p = paper_map.get(s.paper_id)
            sub = sub_map.get(p.subject_id) if p else None
            date_str = (
                s.graded_at.strftime("%Y-%m-%d")
                if isinstance(s.graded_at, datetime)
                else str(s.graded_at)[:10] if s.graded_at else ""
            )

            results.append(
                StudentResultItem(
                    id=s.id,
                    paper=p.title if p else "",
                    code=p.code if p else "",
                    subject=sub.name if sub else "Unknown",
                    subjectColor=sub.color if sub else "#7c3aed",
                    score=s.score if s.score is not None else 0.0,
                    feedback=s.feedback,
                    qBreakdown=s.q_breakdown,
                    date=date_str,
                    submittedAt=s.created_at.isoformat() if isinstance(s.created_at, datetime) else str(s.created_at),
                )
            )
        return results

    def get_student_result_stats(self, student_id: str) -> StudentStatsResponse:
        subs = self._submission_repo.find_by_student(student_id, status="graded")
        if not subs:
            return StudentStatsResponse(
                totalSubmissions=0,
                avgScore=0.0,
                bestScore=0.0,
                improvement=0.0,
                scoreTrend=[],
                bySubject=[],
            )

        # Sort ascending by graded_at
        subs_asc = sorted(
            subs,
            key=lambda s: s.graded_at or datetime.min.replace(tzinfo=s.created_at.tzinfo)
        )

        scores = [s.score if s.score is not None else 0.0 for s in subs_asc]
        total_subs = len(scores)
        avg_score = round(sum(scores) / len(scores))
        best_score = max(scores)
        improvement = scores[-1] - scores[0]

        # Score trend
        score_trend: list[ScoreTrendItem] = []
        for s in subs_asc:
            lbl = ""
            if s.graded_at:
                lbl = s.graded_at.strftime("%d %b")
            score_trend.append(ScoreTrendItem(label=lbl, score=s.score if s.score is not None else 0.0))

        # By subject
        paper_ids = list({s.paper_id for s in subs})
        papers = [self._paper_repo.find_by_id(pid) for pid in paper_ids]
        paper_map = {p.id: p for p in papers if p}

        subject_ids = list({p.subject_id for p in paper_map.values() if p.subject_id})
        subjects = self._subject_repo.find_by_ids(subject_ids)
        sub_map = {s.id: s for s in subjects}

        subject_scores: dict[str, list[float]] = {}
        for s in subs:
            p = paper_map.get(s.paper_id)
            if not p or not p.subject_id:
                continue
            subject_scores.setdefault(p.subject_id, []).append(s.score if s.score is not None else 0.0)

        by_subject: list[SubjectScoreItem] = []
        for sid, arr in subject_scores.items():
            sub = sub_map.get(sid)
            by_subject.append(
                SubjectScoreItem(
                    name=sub.name if sub else "Unknown",
                    color=sub.color if sub else "#7c3aed",
                    avg=round(sum(arr) / len(arr)),
                )
            )

        return StudentStatsResponse(
            totalSubmissions=total_subs,
            avgScore=avg_score,
            bestScore=best_score,
            improvement=improvement,
            scoreTrend=score_trend,
            bySubject=by_subject,
        )

    def export_paper_csv(self, teacher_id: str, paper_id: str) -> tuple[str, str]:
        paper = self._paper_repo.find_by_id_and_teacher(paper_id, teacher_id)
        if not paper:
            raise LookupError("Paper not found or forbidden")

        subject = self._subject_repo.find_by_id(paper.subject_id)
        sub_name = subject.name if subject else "Unknown"

        subs = [
            s for s in self._submission_repo.find_by_paper(paper_id)
            if s.status.value == "graded"
        ]
        subs.sort(key=lambda s: s.created_at)

        student_ids = list({s.student_id for s in subs})
        students = self._user_repo.find_by_ids(student_ids)
        student_map = {s.id: s for s in students}

        output = io.StringIO()
        writer = csv.writer(output, quoting=csv.QUOTE_ALL)
        writer.writerow(["Student", "Email", "Score", "Grade", "Paper", "Subject", "Submitted At"])

        for s in subs:
            st = student_map.get(s.student_id)
            if not st:
                st = self._user_repo.find_by_id(s.student_id)
                if st:
                    student_map[s.student_id] = st

            sc = s.score if s.score is not None else 0.0
            grade = "A" if sc >= 85 else "B" if sc >= 65 else "C" if sc >= 40 else "F"
            sub_at = (
                s.created_at.isoformat()
                if isinstance(s.created_at, datetime)
                else str(s.created_at)
            )
            writer.writerow([
                st.name if st else "Unknown",
                st.email if st else "",
                sc,
                grade,
                paper.title,
                sub_name,
                sub_at,
            ])

        filename = f"{paper.code}_results.csv"
        return output.getvalue(), filename


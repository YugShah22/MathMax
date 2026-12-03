"""
Submission domain model.
Represents a student's submission for a paper.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum


class SubmissionStatus(str, Enum):
    SUBMITTED = "submitted"
    GRADING = "grading"
    GRADED = "graded"


@dataclass
class QuestionBreakdownItem:
    got: float
    full: float


@dataclass
class Submission:
    id: str
    paper_id: str
    student_id: str
    file_path: str
    status: SubmissionStatus = SubmissionStatus.SUBMITTED
    score: float | None = None
    feedback: str | None = None
    q_breakdown: list[dict] = field(default_factory=list)
    graded_at: datetime | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


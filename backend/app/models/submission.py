"""
Submission domain model.
Represents a student's submission for a paper and its automated evaluation lifecycle.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum


class SubmissionStatus(str, Enum):
    SUBMITTED = "submitted"
    AWAITING_PROCESSING = "awaiting_processing"
    GRADING = "grading"
    PROCESSING = "processing"
    OCR_REVIEW_REQUIRED = "ocr_review_required"
    EVALUATED = "evaluated"
    REVIEW_REQUIRED = "review_required"
    GRADED = "graded"
    FAILED = "failed"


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
    evaluation_source: str | None = None
    confidence_score: float | None = None
    review_flags: list[str] = field(default_factory=list)
    overridden_by: str | None = None
    overridden_at: datetime | None = None
    graded_at: datetime | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

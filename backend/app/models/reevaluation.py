"""
Reevaluation domain model.
Represents a student's request for re-evaluating a question in a submission.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum


class ReevaluationStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


@dataclass
class Reevaluation:
    id: str
    submission_id: str
    paper_id: str
    student_id: str
    question: str
    reason: str
    status: ReevaluationStatus = ReevaluationStatus.PENDING
    teacher_note: str | None = None
    resolved_at: datetime | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


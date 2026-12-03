"""
Paper domain model.
Represents an assignment/question paper assigned within a subject.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class Paper:
    id: str
    subject_id: str
    teacher_id: str
    title: str
    code: str
    deadline: datetime | None = None
    qp_path: str | None = None
    solution_path: str | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


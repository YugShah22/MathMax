"""
Subject domain model.
Represents an academic subject/course owned by a teacher.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class Subject:
    id: str
    name: str
    teacher_id: str
    color: str = "#7c3aed"
    join_code: str = ""
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


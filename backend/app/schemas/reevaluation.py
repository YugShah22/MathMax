"""
Pydantic schemas for Reevaluations.
"""
from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field


class ReevaluationCreate(BaseModel):
    submissionId: str = Field(..., min_length=1)
    question: str = Field(..., min_length=1, max_length=32)
    reason: str = Field(..., min_length=1)


class ReevaluationResolve(BaseModel):
    status: str = Field(..., pattern="^(approved|rejected)$")
    teacherNote: str | None = None


class TeacherReevalItem(BaseModel):
    id: str
    student: str
    studentEmail: str
    paper: str
    paperCode: str
    subject: str
    question: str
    reason: str
    status: str
    teacherNote: str | None = None
    date: str


class ReevalListResponse(BaseModel):
    reevaluations: list[TeacherReevalItem]


class ReevalCreateResponse(BaseModel):
    reevaluation: dict[str, Any]


class ReevalResolveResponse(BaseModel):
    reevaluation: dict[str, Any]


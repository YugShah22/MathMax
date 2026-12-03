"""
Pydantic schemas for Subjects.
"""
from __future__ import annotations

from pydantic import BaseModel, Field


class SubjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    color: str = Field(default="#7c3aed", max_length=32)


class SubjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    color: str | None = Field(default=None, max_length=32)


class SubjectResponse(BaseModel):
    id: str
    name: str
    color: str
    joinCode: str


class SubjectWithCounts(BaseModel):
    id: str
    name: str
    color: str
    joinCode: str
    paperCount: int = 0
    enrolledCount: int = 0
    pendingCount: int = 0


class SubjectListResponse(BaseModel):
    subjects: list[SubjectWithCounts]


class SubjectDetailResponse(BaseModel):
    subject: SubjectResponse


class SubjectDeleteResponse(BaseModel):
    ok: bool = True
    deletedPapers: int = 0
    deletedSubmissions: int = 0
    deletedEnrollments: int = 0


"""
Pydantic schemas for Papers.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field


class PaperCreate(BaseModel):
    subjectId: str = Field(..., min_length=1)
    title: str = Field(..., min_length=1, max_length=200)
    deadline: str | None = None
    qpPath: str | None = None
    solutionPath: str | None = None


class PaperUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    deadline: str | None = None
    qpPath: str | None = None
    solutionPath: str | None = None


class PaperResponse(BaseModel):
    id: str
    title: str
    code: str
    deadline: str | datetime | None = None
    date: str = ""
    qpPath: str | None = None
    solutionPath: str | None = None


class PaperWithSubmissions(BaseModel):
    id: str
    title: str
    code: str
    deadline: str | datetime | None = None
    date: str = ""
    submissionCount: int = 0
    qpPath: str | None = None
    solutionPath: str | None = None


class PaperListResponse(BaseModel):
    papers: list[PaperWithSubmissions]


class PaperDetailResponse(BaseModel):
    paper: PaperResponse


class PaperDeleteResponse(BaseModel):
    ok: bool = True
    deletedSubmissions: int = 0


class PaperDeadlineItem(BaseModel):
    id: str
    subjectId: str = ""
    title: str
    subject: str
    subjectColor: str
    code: str
    deadline: str | datetime | None = None
    qpPath: str | None = None
    submitted: bool = False
    submissionId: str | None = None
    submissionStatus: str | None = None
    score: float | None = None
    status: str | None = None
    evaluationSource: str | None = None
    feedback: str | None = None
    qBreakdown: list[dict[str, Any]] = []
    date: str | None = None


class PaperDeadlinesResponse(BaseModel):
    papers: list[PaperDeadlineItem]


class PaperLookupItem(BaseModel):
    id: str
    title: str
    subject: str
    subjectColor: str
    code: str
    deadline: str | datetime | None = None
    qpPath: str | None = None


class PaperLookupResponse(BaseModel):
    paper: PaperLookupItem


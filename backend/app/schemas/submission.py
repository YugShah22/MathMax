"""
Pydantic schemas for Submissions.
"""
from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, Field


class QuestionBreakdownItemSchema(BaseModel):
    got: float
    full: float


class SubmissionCreate(BaseModel):
    paperId: str = Field(..., min_length=1)
    filePath: str = Field(..., min_length=1)


class SubmissionMarksUpdate(BaseModel):
    qBreakdown: list[QuestionBreakdownItemSchema]


class SubmissionListItem(BaseModel):
    id: str
    student: str
    studentEmail: str
    score: float | None = None
    status: str
    feedback: str | None = None
    evaluationSource: str | None = None
    confidenceScore: float | None = None
    reviewFlags: list[str] = []
    submittedAt: datetime | str | None = None
    gradedAt: datetime | str | None = None
    filePath: str
    qBreakdown: list[QuestionBreakdownItemSchema] = []


class SubmissionListResponse(BaseModel):
    submissions: list[SubmissionListItem]


class SubmissionCreateItem(BaseModel):
    id: str
    score: float | None
    status: str
    feedback: str | None
    evaluationSource: str | None = None
    qBreakdown: list[QuestionBreakdownItemSchema] = []


class SubmissionCreateResponse(BaseModel):
    submission: SubmissionCreateItem


class SubmissionDetailItem(BaseModel):
    id: str
    student: str
    studentEmail: str
    paper: str
    paperCode: str
    score: float | None = None
    feedback: str | None = None
    evaluationSource: str | None = None
    confidenceScore: float | None = None
    reviewFlags: list[str] = []
    qBreakdown: list[QuestionBreakdownItemSchema] = []
    status: str
    filePath: str
    submittedAt: datetime | str | None = None
    gradedAt: datetime | str | None = None


class SubmissionDetailResponse(BaseModel):
    submission: SubmissionDetailItem


class SubmissionMarksItem(BaseModel):
    id: str
    score: float
    status: str = "graded"
    evaluationSource: str | None = None
    qBreakdown: list[QuestionBreakdownItemSchema] = []


class SubmissionMarksResponse(BaseModel):
    submission: SubmissionMarksItem


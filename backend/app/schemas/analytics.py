"""
Pydantic schemas for Analytics and Results.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any
from pydantic import BaseModel


class AnalyticsStudentItem(BaseModel):
    name: str
    email: str
    score: float
    rank: int


class AnalyticsResponse(BaseModel):
    totalSubmissions: int
    avg: float
    passRate: float
    highest: float
    lowest: float
    scores: list[float]
    students: list[AnalyticsStudentItem]


class ScoreTrendItem(BaseModel):
    label: str
    score: float


class SubjectScoreItem(BaseModel):
    name: str
    color: str
    avg: float


class StudentStatsResponse(BaseModel):
    totalSubmissions: int
    avgScore: float
    bestScore: float
    improvement: float
    scoreTrend: list[ScoreTrendItem]
    bySubject: list[SubjectScoreItem]


class StudentResultItem(BaseModel):
    id: str
    paper: str
    code: str
    subject: str
    subjectColor: str
    score: float
    evaluationSource: str | None = None
    feedback: str | None = None
    qBreakdown: list[Any] = []
    date: str
    submittedAt: datetime | str | None = None


class StudentResultsResponse(BaseModel):
    results: list[StudentResultItem]


"""
Pydantic schemas for Enrollments.
"""
from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field


class EnrollmentCreate(BaseModel):
    joinCode: str = Field(..., min_length=1)


class EnrollmentResolve(BaseModel):
    status: str = Field(..., pattern="^(approved|rejected)$")


class TeacherEnrollmentItem(BaseModel):
    id: str
    student: str
    studentEmail: str
    subject: str
    subjectId: str
    subjectColor: str = "#7c3aed"
    status: str
    date: str


class StudentEnrollmentItem(BaseModel):
    id: str
    subject: str
    subjectId: str
    color: str
    subjectColor: str
    teacherName: str
    status: str
    date: str


class EnrollmentListResponse(BaseModel):
    enrollments: list[Any]


class EnrollmentCreateResponse(BaseModel):
    enrollment: dict[str, Any]
    message: str = "Join request sent!"


class EnrollmentResolveResponse(BaseModel):
    enrollment: dict[str, Any]


"""
FastAPI router for Subjects.
"""
from __future__ import annotations

import logging
from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies.academic import get_subject_service
from app.api.dependencies.auth import require_teacher
from app.models.user import User
from app.schemas.subject import (
    SubjectCreate,
    SubjectUpdate,
    SubjectListResponse,
    SubjectDetailResponse,
    SubjectResponse,
    SubjectDeleteResponse,
)
from app.services.subject_service import SubjectService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/subjects", tags=["Subjects"])


@router.get("", response_model=SubjectListResponse)
def list_subjects(
    current_user: User = Depends(require_teacher),
    service: SubjectService = Depends(get_subject_service),
) -> SubjectListResponse:
    """Teacher: list all subjects with paper, enrolled, and pending counts."""
    subjects = service.list_teacher_subjects(current_user.id)
    return SubjectListResponse(subjects=subjects)


@router.post("", response_model=SubjectDetailResponse, status_code=status.HTTP_201_CREATED)
def create_subject(
    payload: SubjectCreate,
    current_user: User = Depends(require_teacher),
    service: SubjectService = Depends(get_subject_service),
) -> SubjectDetailResponse:
    """Teacher: create a new subject with auto-generated unique join code."""
    try:
        subject = service.create_subject(current_user.id, payload.name, payload.color)
        return SubjectDetailResponse(
            subject=SubjectResponse(
                id=subject.id,
                name=subject.name,
                color=subject.color,
                joinCode=subject.join_code,
            )
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.patch("/{subject_id}", response_model=SubjectDetailResponse)
def update_subject(
    subject_id: str,
    payload: SubjectUpdate,
    current_user: User = Depends(require_teacher),
    service: SubjectService = Depends(get_subject_service),
) -> SubjectDetailResponse:
    """Teacher: update subject name or color."""
    try:
        subject = service.update_subject(current_user.id, subject_id, payload.name, payload.color)
        return SubjectDetailResponse(
            subject=SubjectResponse(
                id=subject.id,
                name=subject.name,
                color=subject.color,
                joinCode=subject.join_code,
            )
        )
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.delete("/{subject_id}", response_model=SubjectDeleteResponse)
def delete_subject(
    subject_id: str,
    current_user: User = Depends(require_teacher),
    service: SubjectService = Depends(get_subject_service),
) -> SubjectDeleteResponse:
    """Teacher: cascade delete subject and its papers, submissions, and enrollments."""
    try:
        res = service.delete_subject(current_user.id, subject_id)
        return SubjectDeleteResponse(**res)
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


"""
FastAPI router for Enrollments.
"""
from __future__ import annotations

import logging
from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies.academic import get_enrollment_service
from app.api.dependencies.auth import get_current_user, require_teacher, require_student
from app.models.user import User
from app.schemas.enrollment import (
    EnrollmentCreate,
    EnrollmentResolve,
    EnrollmentListResponse,
    EnrollmentCreateResponse,
    EnrollmentResolveResponse,
)
from app.services.enrollment_service import EnrollmentService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/enrollments", tags=["Enrollments"])


@router.get("", response_model=EnrollmentListResponse)
def list_enrollments(
    current_user: User = Depends(get_current_user),
    service: EnrollmentService = Depends(get_enrollment_service),
) -> EnrollmentListResponse:
    """Teacher lists subject requests; Student lists joined subjects."""
    items = service.list_enrollments(current_user.id, current_user.role.value)
    return EnrollmentListResponse(enrollments=items)


@router.post("", response_model=EnrollmentCreateResponse, status_code=status.HTTP_201_CREATED)
def join_subject(
    payload: EnrollmentCreate,
    current_user: User = Depends(require_student),
    service: EnrollmentService = Depends(get_enrollment_service),
) -> EnrollmentCreateResponse:
    """Student joins a subject by join code."""
    try:
        res = service.join_subject(current_user.id, payload.joinCode)
        return EnrollmentCreateResponse(enrollment=res, message="Join request sent!")
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except FileExistsError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.patch("/{enrollment_id}", response_model=EnrollmentResolveResponse)
def resolve_enrollment(
    enrollment_id: str,
    payload: EnrollmentResolve,
    current_user: User = Depends(require_teacher),
    service: EnrollmentService = Depends(get_enrollment_service),
) -> EnrollmentResolveResponse:
    """Teacher approves or rejects an enrollment request."""
    try:
        res = service.resolve_enrollment(current_user.id, enrollment_id, payload.status)
        return EnrollmentResolveResponse(enrollment=res)
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


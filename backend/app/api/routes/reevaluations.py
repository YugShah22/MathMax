"""
FastAPI router for Reevaluations.
"""
from __future__ import annotations

import logging
from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies.academic import get_reevaluation_service
from app.api.dependencies.auth import require_teacher, require_student
from app.models.user import User
from app.schemas.reevaluation import (
    ReevaluationCreate,
    ReevaluationResolve,
    ReevalListResponse,
    ReevalCreateResponse,
    ReevalResolveResponse,
)
from app.services.reevaluation_service import ReevaluationService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/reevaluations", tags=["Reevaluations"])


@router.get("", response_model=ReevalListResponse)
def list_reevaluations(
    current_user: User = Depends(require_teacher),
    service: ReevaluationService = Depends(get_reevaluation_service),
) -> ReevalListResponse:
    """Teacher: list all reevaluation requests for papers owned by teacher."""
    items = service.list_teacher_reevaluations(current_user.id)
    return ReevalListResponse(reevaluations=items)


@router.post("", response_model=ReevalCreateResponse, status_code=status.HTTP_201_CREATED)
def request_reevaluation(
    payload: ReevaluationCreate,
    current_user: User = Depends(require_student),
    service: ReevaluationService = Depends(get_reevaluation_service),
) -> ReevalCreateResponse:
    """Student: submit a reevaluation request for a question."""
    try:
        res = service.request_reevaluation(
            current_user.id, payload.submissionId, payload.question, payload.reason
        )
        return ReevalCreateResponse(reevaluation=res)
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except FileExistsError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.patch("/{reevaluation_id}", response_model=ReevalResolveResponse)
def resolve_reevaluation(
    reevaluation_id: str,
    payload: ReevaluationResolve,
    current_user: User = Depends(require_teacher),
    service: ReevaluationService = Depends(get_reevaluation_service),
) -> ReevalResolveResponse:
    """Teacher: approve or reject a reevaluation request."""
    try:
        res = service.resolve_reevaluation(
            current_user.id, reevaluation_id, payload.status, payload.teacherNote
        )
        return ReevalResolveResponse(reevaluation=res)
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


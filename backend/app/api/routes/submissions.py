"""
FastAPI router for Submissions.
"""
from __future__ import annotations

import logging
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.dependencies.academic import get_submission_service
from app.api.dependencies.auth import get_current_user, require_teacher, require_student
from app.models.user import User
from app.schemas.submission import (
    SubmissionCreate,
    SubmissionMarksUpdate,
    SubmissionListResponse,
    SubmissionCreateResponse,
    SubmissionCreateItem,
    SubmissionDetailResponse,
    SubmissionMarksResponse,
    SubmissionMarksItem,
    QuestionBreakdownItemSchema,
)
from app.services.submission_service import SubmissionService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/submissions", tags=["Submissions"])


@router.get("", response_model=SubmissionListResponse)
def list_submissions(
    paperId: str = Query(..., description="Paper ID"),
    current_user: User = Depends(require_teacher),
    service: SubmissionService = Depends(get_submission_service),
) -> SubmissionListResponse:
    """Teacher: list submissions for a paper."""
    try:
        submissions = service.list_submissions_for_paper(current_user.id, paperId)
        return SubmissionListResponse(submissions=submissions)
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.post("", response_model=SubmissionCreateResponse, status_code=status.HTTP_201_CREATED)
def create_submission(
    payload: SubmissionCreate,
    current_user: User = Depends(require_student),
    service: SubmissionService = Depends(get_submission_service),
) -> SubmissionCreateResponse:
    """Student: submit an answer sheet for review."""
    try:
        sub = service.submit_paper(current_user.id, payload.paperId, payload.filePath)
        return SubmissionCreateResponse(
            submission=SubmissionCreateItem(
                id=sub.id,
                score=sub.score,
                status=sub.status.value,
                feedback=sub.feedback,
                evaluationSource=sub.evaluation_source,
                qBreakdown=[QuestionBreakdownItemSchema(got=q["got"], full=q["full"]) for q in sub.q_breakdown],
            )
        )
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except FileExistsError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/{submission_id}", response_model=SubmissionDetailResponse)
def get_submission(
    submission_id: str,
    current_user: User = Depends(get_current_user),
    service: SubmissionService = Depends(get_submission_service),
) -> SubmissionDetailResponse:
    """Teacher or Student owner: get submission details."""
    try:
        item = service.get_submission_detail(current_user.id, current_user.role.value, submission_id)
        return SubmissionDetailResponse(submission=item)
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))


@router.patch("/{submission_id}/marks", response_model=SubmissionMarksResponse)
def update_marks(
    submission_id: str,
    payload: SubmissionMarksUpdate,
    current_user: User = Depends(require_teacher),
    service: SubmissionService = Depends(get_submission_service),
) -> SubmissionMarksResponse:
    """Teacher: override question marks and recalculate total score."""
    try:
        sub = service.update_marks(current_user.id, submission_id, payload.qBreakdown)
        return SubmissionMarksResponse(
            submission=SubmissionMarksItem(
                id=sub.id,
                score=sub.score,
                status=sub.status.value,
                evaluationSource=sub.evaluation_source,
                qBreakdown=[QuestionBreakdownItemSchema(got=q["got"], full=q["full"]) for q in sub.q_breakdown],
            )
        )
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


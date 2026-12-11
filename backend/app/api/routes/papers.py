"""
FastAPI router for Papers.
"""
from __future__ import annotations

import logging
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.dependencies.academic import get_paper_service
from app.api.dependencies.auth import get_current_user, require_teacher, require_student
from app.models.user import User
from app.schemas.paper import (
    PaperCreate,
    PaperUpdate,
    PaperListResponse,
    PaperDetailResponse,
    PaperResponse,
    PaperDeleteResponse,
    PaperDeadlinesResponse,
    PaperLookupResponse,
)
from app.services.paper_service import PaperService, format_date_ymd, format_deadline_iso

from app.utils.storage import validate_academic_attachment

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/papers", tags=["Papers"])


@router.get("", response_model=PaperListResponse)
def list_papers(
    subjectId: str = Query(..., description="Subject ID"),
    current_user: User = Depends(require_teacher),
    service: PaperService = Depends(get_paper_service),
) -> PaperListResponse:
    """Teacher: list papers for a subject with submission count."""
    try:
        papers = service.list_papers_by_subject(current_user.id, subjectId)
        return PaperListResponse(papers=papers)
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.post("", response_model=PaperDetailResponse, status_code=status.HTTP_201_CREATED)
def create_paper(
    payload: PaperCreate,
    current_user: User = Depends(require_teacher),
    service: PaperService = Depends(get_paper_service),
) -> PaperDetailResponse:
    """Teacher: create a paper with auto-generated unique code."""
    try:
        validate_academic_attachment(payload.qpPath, "qp", current_user.id)
        validate_academic_attachment(payload.solutionPath, "solution", current_user.id)
        paper = service.create_paper(
            current_user.id,
            payload.subjectId,
            payload.title,
            payload.deadline,
            qp_path=payload.qpPath,
            solution_path=payload.solutionPath,
        )
        return PaperDetailResponse(
            paper=PaperResponse(
                id=paper.id,
                title=paper.title,
                code=paper.code,
                deadline=format_deadline_iso(paper.deadline),
                date=format_date_ymd(paper.created_at),
                qpPath=paper.qp_path,
                solutionPath=paper.solution_path,
            )
        )
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/deadlines", response_model=PaperDeadlinesResponse)
def get_deadlines(
    current_user: User = Depends(require_student),
    service: PaperService = Depends(get_paper_service),
) -> PaperDeadlinesResponse:
    """Student: list papers from enrolled subjects with submission status."""
    papers = service.list_deadlines_for_student(current_user.id)
    return PaperDeadlinesResponse(papers=papers)


@router.get("/lookup", response_model=PaperLookupResponse)
def lookup_paper(
    code: str = Query(..., description="Unique paper code"),
    _current_user: User = Depends(get_current_user),
    service: PaperService = Depends(get_paper_service),
) -> PaperLookupResponse:
    """Lookup paper details by code."""
    try:
        paper = service.lookup_paper_by_code(code)
        return PaperLookupResponse(paper=paper)
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.patch("/{paper_id}", response_model=PaperDetailResponse)
def update_paper(
    paper_id: str,
    payload: PaperUpdate,
    current_user: User = Depends(require_teacher),
    service: PaperService = Depends(get_paper_service),
) -> PaperDetailResponse:
    """Teacher: update paper title, deadline, or uploaded file paths."""
    try:
        paper = service.update_paper(
            current_user.id,
            paper_id,
            title=payload.title,
            deadline=payload.deadline,
            deadline_provided=("deadline" in payload.model_fields_set),
            qp_path=payload.qpPath,
            solution_path=payload.solutionPath,
        )
        return PaperDetailResponse(
            paper=PaperResponse(
                id=paper.id,
                title=paper.title,
                code=paper.code,
                deadline=format_deadline_iso(paper.deadline),
                date=format_date_ymd(paper.created_at),
                qpPath=paper.qp_path,
                solutionPath=paper.solution_path,
            )
        )
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.delete("/{paper_id}", response_model=PaperDeleteResponse)
def delete_paper(
    paper_id: str,
    current_user: User = Depends(require_teacher),
    service: PaperService = Depends(get_paper_service),
) -> PaperDeleteResponse:
    """Teacher: delete paper and its submissions."""
    try:
        res = service.delete_paper(current_user.id, paper_id)
        return PaperDeleteResponse(**res)
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


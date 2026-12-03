"""
FastAPI router for Paper Analytics.
"""
from __future__ import annotations

import logging
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.dependencies.academic import get_analytics_service
from app.api.dependencies.auth import require_teacher
from app.models.user import User
from app.schemas.analytics import AnalyticsResponse
from app.services.analytics_service import AnalyticsService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("", response_model=AnalyticsResponse)
def get_analytics(
    paperId: str = Query(..., description="Paper ID"),
    current_user: User = Depends(require_teacher),
    service: AnalyticsService = Depends(get_analytics_service),
) -> AnalyticsResponse:
    """Teacher: view analytics, distribution, and ranked students for a paper."""
    try:
        return service.get_paper_analytics(current_user.id, paperId)
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


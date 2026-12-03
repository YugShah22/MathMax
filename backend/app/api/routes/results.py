"""
FastAPI router for Results and Student Result Stats.
"""
from __future__ import annotations

import logging
from fastapi import APIRouter, Depends

from app.api.dependencies.academic import get_analytics_service
from app.api.dependencies.auth import require_student
from app.models.user import User
from app.schemas.analytics import StudentResultsResponse, StudentStatsResponse
from app.services.analytics_service import AnalyticsService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/results", tags=["Results"])


@router.get("", response_model=StudentResultsResponse)
def get_results(
    current_user: User = Depends(require_student),
    service: AnalyticsService = Depends(get_analytics_service),
) -> StudentResultsResponse:
    """Student: list all graded submissions with paper and subject details."""
    results = service.get_student_results(current_user.id)
    return StudentResultsResponse(results=results)


@router.get("/stats", response_model=StudentStatsResponse)
def get_result_stats(
    current_user: User = Depends(require_student),
    service: AnalyticsService = Depends(get_analytics_service),
) -> StudentStatsResponse:
    """Student home: aggregate performance stats and score trend."""
    return service.get_student_result_stats(current_user.id)


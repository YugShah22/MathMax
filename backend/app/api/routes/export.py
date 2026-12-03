"""
FastAPI router for CSV Export.
"""
from __future__ import annotations

import logging
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.api.dependencies.academic import get_analytics_service
from app.api.dependencies.auth import require_teacher
from app.models.user import User
from app.services.analytics_service import AnalyticsService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/export", tags=["Export"])


@router.get("/csv")
def export_csv(
    paperId: str = Query(..., description="Paper ID"),
    current_user: User = Depends(require_teacher),
    service: AnalyticsService = Depends(get_analytics_service),
) -> Response:
    """Teacher: download CSV of all graded submissions for a paper."""
    try:
        csv_data, filename = service.export_paper_csv(current_user.id, paperId)
        return Response(
            content=csv_data,
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


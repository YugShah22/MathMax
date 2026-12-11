"""
FastAPI router for Academic File Uploads.
Reuses Phase 3 storage validation (extension, MIME, size limit, magic-byte check,
path traversal protection) and provides authenticated file retrieval.
"""
from __future__ import annotations

import logging
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse

from app.api.dependencies.academic import (
    get_enrollment_repo,
    get_paper_repo,
    get_submission_repo,
)
from app.api.dependencies.auth import get_current_user
from app.models.enrollment import EnrollmentStatus
from app.models.user import User, UserRole
from app.repositories.enrollment_repository import EnrollmentRepository
from app.repositories.paper_repository import PaperRepository
from app.repositories.submission_repository import SubmissionRepository
from app.schemas.upload import FileUploadResponse
from app.utils.storage import (
    MAX_FILE_SIZE_BYTES,
    resolve_academic_file_path,
    save_academic_file,
    validate_upload,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/upload", tags=["Uploads"])


@router.post("", response_model=FileUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_file(
    file: UploadFile = File(...),
    type: str = Form(default="general"),
    current_user: User = Depends(get_current_user),
) -> FileUploadResponse:
    """Upload an academic file (QP, answer sheet, or solution) using Phase 3 validation."""
    if not file or not file.filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No file uploaded")

    content = await file.read(MAX_FILE_SIZE_BYTES + 1)
    try:
        validate_upload(
            filename=file.filename,
            content_type=file.content_type or "",
            file_size=len(content),
            data=content,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    relative_path = save_academic_file(content, file.filename, upload_type=type, owner_id=current_user.id)
    return FileUploadResponse(filePath=relative_path)


@router.get("/file", summary="Download an uploaded academic file")
def download_academic_file(
    path: str = Query(..., description="Relative filePath returned by upload"),
    current_user: User = Depends(get_current_user),
    paper_repo: PaperRepository = Depends(get_paper_repo),
    submission_repo: SubmissionRepository = Depends(get_submission_repo),
    enrollment_repo: EnrollmentRepository = Depends(get_enrollment_repo),
) -> FileResponse:
    """Download an uploaded academic file with ownership/enrollment authorization."""
    resolved = resolve_academic_file_path(path)
    if not resolved:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")

    if current_user.role != UserRole.ADMIN:
        authorized = False
        paper = paper_repo.find_by_file_path(path)
        if paper:
            if current_user.role == UserRole.TEACHER and paper.teacher_id == current_user.id:
                authorized = True
            elif current_user.role == UserRole.STUDENT and paper.qp_path == path:
                enr = enrollment_repo.find_by_subject_and_student(paper.subject_id, current_user.id)
                if enr and enr.status == EnrollmentStatus.APPROVED:
                    authorized = True

        if not authorized:
            sub = submission_repo.find_by_file_path(path)
            if sub:
                if current_user.role == UserRole.STUDENT and sub.student_id == current_user.id:
                    authorized = True
                elif current_user.role == UserRole.TEACHER:
                    sub_paper = paper_repo.find_by_id_and_teacher(sub.paper_id, current_user.id)
                    if sub_paper:
                        authorized = True

        if not authorized:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")

    return FileResponse(str(resolved), filename=Path(resolved).name)

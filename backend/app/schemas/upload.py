"""
Pydantic schemas for File Uploads.
"""
from __future__ import annotations

from pydantic import BaseModel


class FileUploadResponse(BaseModel):
    filePath: str


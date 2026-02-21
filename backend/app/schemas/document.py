"""
app/schemas/document.py
========================
Pydantic schemas for document and chunk endpoints.
"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class DocumentResponse(BaseModel):
    id: int
    filename: str
    status: str
    file_size_bytes: Optional[int]
    chunk_size: Optional[int]
    chunk_overlap: Optional[int]
    created_at: datetime

    model_config = {"from_attributes": True}


class DocumentListResponse(BaseModel):
    total: int
    documents: list[DocumentResponse]


class ChunkResponse(BaseModel):
    id: int
    chunk_index: int
    content: str
    document_id: int

    model_config = {"from_attributes": True}

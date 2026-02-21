"""
app/schemas/query.py
=====================
Pydantic schemas for the RAG query endpoint and history.
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=2000)
    top_k: int = Field(default=5, ge=1, le=20)    # Validated range prevents expensive queries


class SourceReference(BaseModel):
    chunk_id: int
    document_id: int
    filename: str
    chunk_index: int
    content: str                                    # Snippet shown in UI


class QueryResponse(BaseModel):
    question: str
    answer: str
    sources: list[SourceReference]
    tokens_used: Optional[int] = None
    model: Optional[str] = None


class QueryHistoryItem(BaseModel):
    id: int
    question: str
    answer: str
    created_at: datetime

    model_config = {"from_attributes": True}


class QueryHistoryResponse(BaseModel):
    total: int
    items: list[QueryHistoryItem]

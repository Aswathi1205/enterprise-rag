"""
app/api/query.py
=================
RAG query endpoint and query history.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, get_db
from app.models.query_history import QueryHistory
from app.models.user import User
from app.schemas.query import QueryHistoryItem, QueryHistoryResponse, QueryRequest, QueryResponse
from app.services.rag import run_rag_pipeline

router = APIRouter(prefix="/query", tags=["Query"])


@router.post("/", response_model=QueryResponse)
def query_documents(
    payload: QueryRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> QueryResponse:
    """
    Main RAG endpoint.

    1. Embeds the question.
    2. Retrieves top-K relevant chunks from pgvector.
    3. Calls LLM to generate a grounded answer.
    4. Logs usage and saves to history.

    Returns the answer with source document references.
    """
    return run_rag_pipeline(
        db=db,
        user_id=current_user.id,
        question=payload.question,
        top_k=payload.top_k,
    )


@router.get("/history", response_model=QueryHistoryResponse)
def get_history(
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> QueryHistoryResponse:
    """
    Return paginated query history for the current user.
    Ordered by most recent first.
    """
    query = (
        db.query(QueryHistory)
        .filter(QueryHistory.user_id == current_user.id)
        .order_by(QueryHistory.created_at.desc())
    )

    total = query.count()
    items = query.offset(skip).limit(limit).all()

    return QueryHistoryResponse(total=total, items=items)

"""
app/api/admin.py
=================
Admin-only endpoints.
Protected by require_admin dependency — raises 403 for non-admins.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import get_db, require_admin
from app.models.llm_usage_log import LLMUsageLog
from app.models.user import User
from app.schemas.auth import UserResponse

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/users", response_model=list[UserResponse])
def list_all_users(
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),   # The dependency enforces Admin role
) -> list[UserResponse]:
    """List all registered users (Admin only)."""
    return db.query(User).offset(skip).limit(limit).all()


@router.get("/usage-stats")
def usage_stats(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """
    Return aggregated LLM usage stats across all users.
    In production, move heavy aggregation to a read replica.
    """
    from sqlalchemy import func
    stats = db.query(
        LLMUsageLog.model,
        func.sum(LLMUsageLog.total_tokens).label("total_tokens"),
        func.sum(LLMUsageLog.estimated_cost_usd).label("total_cost_usd"),
        func.count(LLMUsageLog.id).label("call_count"),
        func.avg(LLMUsageLog.latency_ms).label("avg_latency_ms"),
    ).group_by(LLMUsageLog.model).all()

    return [
        {
            "model": s.model,
            "total_tokens": s.total_tokens,
            "total_cost_usd": round(s.total_cost_usd or 0, 4),
            "call_count": s.call_count,
            "avg_latency_ms": round(s.avg_latency_ms or 0, 1),
        }
        for s in stats
    ]

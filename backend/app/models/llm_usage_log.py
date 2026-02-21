"""
app/models/llm_usage_log.py
============================
Logs every LLM API call — critical for:
  - Cost accounting (tokens * price per token)
  - Rate limit monitoring
  - Performance profiling (latency_ms)
  - Debugging unexpected answers

Interview tip: In production you'd ship these to a time-series
database (e.g., InfluxDB) or a data warehouse for dashboards.
"""
from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class LLMUsageLog(Base):
    __tablename__ = "llm_usage_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    model: Mapped[str] = mapped_column(String(100), nullable=False)         # e.g. "gpt-3.5-turbo"
    prompt_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completion_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    latency_ms: Mapped[float] = mapped_column(Float, nullable=True)         # End-to-end LLM call time
    estimated_cost_usd: Mapped[float] = mapped_column(Float, nullable=True) # Calculated at log time
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )

    # Relationship (nullable FK — log survives if user is deleted)
    user = relationship("User", back_populates="llm_usage_logs")

    def __repr__(self) -> str:
        return f"<LLMUsageLog id={self.id} model={self.model} tokens={self.total_tokens}>"

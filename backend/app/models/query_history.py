"""
app/models/query_history.py
============================
Tracks every query a user makes — enables audit trail, analytics,
and the query history feature in the UI.

Storing source_chunks as JSON text (rather than a FK list) is a
deliberate denormalization: chunk content captured at query time so
history remains accurate even if chunks are later deleted.
"""
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class QueryHistory(Base):
    __tablename__ = "query_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    question: Mapped[str] = mapped_column(Text, nullable=False)
    answer: Mapped[str] = mapped_column(Text, nullable=False)
    # JSON-serialised list of {"chunk_id": int, "content": str, "document": str}
    source_chunks_json: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )

    # Relationship
    user = relationship("User", back_populates="query_history")

    def __repr__(self) -> str:
        return f"<QueryHistory id={self.id} user={self.user_id}>"

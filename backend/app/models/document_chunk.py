"""
app/models/document_chunk.py
=============================
Document chunk model with pgvector embedding column.

KEY INTERVIEW CONCEPT:
  The `embedding` column stores a 384-dimensional float vector.
  pgvector creates an HNSW or IVFFlat index on this column
  for Approximate Nearest Neighbor (ANN) search — this is what
  makes similarity_search fast at scale (O(log n) vs O(n) brute force).
"""
from datetime import datetime, timezone

from pgvector.sqlalchemy import Vector
from sqlalchemy import DateTime, ForeignKey, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.config import settings
from app.db.base import Base


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    document_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True
    )
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)       # Position in document
    content: Mapped[str] = mapped_column(Text, nullable=False)              # Raw text of the chunk
    embedding: Mapped[list] = mapped_column(
        Vector(settings.EMBEDDING_DIMENSIONS), nullable=True               # pgvector column
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationship
    document = relationship("Document", back_populates="chunks")

    def __repr__(self) -> str:
        return f"<DocumentChunk id={self.id} doc={self.document_id} idx={self.chunk_index}>"

"""
app/services/vector_store.py
=============================
pgvector-backed semantic search.

FAISS vs pgvector (interview answer):
--------------------------------------
FAISS:
  + Blazing fast ANN search (pure C++, in-memory)
  + No DB overhead
  - Data lives only in memory/disk; no SQL joins possible
  - Must manage persistence separately
  - Can't filter by user_id or document_id at vector search time

pgvector:
  + Runs inside PostgreSQL — single service to operate
  + ACID transactions, SQL joins, FK integrity
  + Filter by doc_id / user_id in the same query (crucial for multi-tenant)
  + HNSW and IVFFlat indexes for fast ANN at scale
  - Slower than FAISS at very large scale (>10M vectors)

VERDICT: pgvector is the right choice until you have millions of docs
         and need sub-millisecond latency — then migrate to a dedicated
         vector DB (Pinecone, Weaviate, Qdrant).
"""
import json
from typing import List

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging_config import get_logger
from app.models.document_chunk import DocumentChunk

logger = get_logger(__name__)


def store_chunks(
    db: Session,
    document_id: int,
    chunks: List[str],
    embeddings: List[List[float]],
) -> List[DocumentChunk]:
    """
    Persist text chunks and their embeddings to the database.

    Args:
        db: SQLAlchemy session
        document_id: ID of the parent document
        chunks: List of text strings
        embeddings: Corresponding embedding vectors

    Returns:
        List of persisted DocumentChunk ORM objects.
    """
    assert len(chunks) == len(embeddings), "chunks and embeddings must be same length"

    db_chunks = []
    for idx, (content, embedding) in enumerate(zip(chunks, embeddings)):
        chunk = DocumentChunk(
            document_id=document_id,
            chunk_index=idx,
            content=content,
            embedding=embedding,
        )
        db.add(chunk)
        db_chunks.append(chunk)

    db.commit()
    logger.info(f"Stored {len(db_chunks)} chunks for document_id={document_id}.")
    return db_chunks


def similarity_search(
    db: Session,
    query_embedding: List[float],
    top_k: int = 5,
    document_ids: List[int] | None = None,
) -> List[DocumentChunk]:
    """
    Find the top-K most similar chunks using cosine distance (<=>).

    WHY cosine distance instead of L2?
    - Our embeddings are L2-normalised (embedding_service normalises them).
    - For unit vectors: cosine_similarity = 1 - cosine_distance
      and cosine_distance = 0.5 * L2_distance² → they're equivalent.
    - But cosine distance is the idiomatic pgvector operator for text.

    Args:
        db: SQLAlchemy session
        query_embedding: The query's vector representation
        top_k: Number of results to return
        document_ids: Optional filter (multi-tenant isolation or per-doc query)

    Returns:
        List of DocumentChunk objects ordered by similarity (highest first).
    """
    # Build base query using pgvector cosine distance operator <=>
    query = db.query(DocumentChunk).filter(DocumentChunk.embedding.isnot(None))

    if document_ids:
        query = query.filter(DocumentChunk.document_id.in_(document_ids))

    # Order by cosine distance ascending (smaller = more similar)
    results = (
        query
        .order_by(DocumentChunk.embedding.cosine_distance(query_embedding))
        .limit(top_k)
        .all()
    )

    logger.info(f"Similarity search returned {len(results)} chunks (top_k={top_k}).")
    return results


def create_vector_index(db: Session) -> None:
    """
    Create an HNSW index on the embedding column for fast ANN search.

    HNSW (Hierarchical Navigable Small World):
    - O(log n) search time vs O(n) brute force
    - Higher memory usage but significantly faster at scale
    - m=16: connectivity parameter; ef_construction=64: index build quality
    
    Run this once after initial bulk data load.
    """
    logger.info("Creating HNSW index on document_chunks.embedding...")
    db.execute(text("""
        CREATE INDEX IF NOT EXISTS document_chunks_embedding_hnsw_idx
        ON document_chunks
        USING hnsw (embedding vector_cosine_ops)
        WITH (m = 16, ef_construction = 64);
    """))
    db.commit()
    logger.info("HNSW index created successfully.")

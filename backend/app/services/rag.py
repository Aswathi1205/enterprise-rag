"""
app/services/rag.py
====================
Core RAG (Retrieval-Augmented Generation) orchestration.

RAG Pipeline:
  1. Embed the user's question → query_vector
  2. Retrieve top-K similar chunks from pgvector
  3. Build a prompt with retrieved context
  4. Call LLM (OpenAI or local fallback)
  5. Return answer + source references

HOW RAG REDUCES HALLUCINATIONS:
---------------------------------
Vanilla LLMs generate text based on training data — they will confidently
make up (hallucinate) facts not in their training set.

RAG grounds the LLM:
  - The system prompt instructs it to answer ONLY from provided context.
  - If the answer isn't in the retrieved chunks, it should say so.
  - Setting temperature=0 makes output deterministic, reducing creative drift.
  - Returning source references lets users verify claims.

SCALING RAG:
-------------
1. Async embedding pipeline: offload chunk processing to Celery + Redis.
2. HNSW index on pgvector for O(log n) ANN search.
3. Horizontal FastAPI scaling behind Nginx/load balancer.
4. Cache embeddings of frequent queries (Redis TTL).
5. Migrate to dedicated vector DB (Pinecone/Qdrant) beyond ~5M chunks.
"""
import json
import time
from typing import List, Tuple

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging_config import get_logger
from app.models.document_chunk import DocumentChunk
from app.models.llm_usage_log import LLMUsageLog
from app.models.query_history import QueryHistory
from app.schemas.query import QueryResponse, SourceReference
from app.services.embedding import embedding_service
from app.services.vector_store import similarity_search

logger = get_logger(__name__)

# Token cost per model (USD per 1K tokens) — used for cost estimation
TOKEN_COST = {
    "gpt-3.5-turbo": {"input": 0.0005, "output": 0.0015},
    "gpt-4": {"input": 0.03, "output": 0.06},
}

MAX_CONTEXT_CHARS = 8000  # Guard against exceeding LLM context window


def _build_context(chunks: List[DocumentChunk]) -> str:
    """
    Concatenate retrieved chunks into a single context string.
    Truncate if necessary to stay within LLM context limits.
    """
    parts = []
    total_chars = 0
    for chunk in chunks:
        section = f"[Source: doc_id={chunk.document_id}, chunk={chunk.chunk_index}]\n{chunk.content}"
        if total_chars + len(section) > MAX_CONTEXT_CHARS:
            logger.warning("Context truncated to stay within MAX_CONTEXT_CHARS limit.")
            break
        parts.append(section)
        total_chars += len(section)
    return "\n\n---\n\n".join(parts)


def _call_openai(question: str, context: str) -> Tuple[str, int, int, str]:
    """
    Call the OpenAI Chat Completions API.
    Returns: (answer, prompt_tokens, completion_tokens, model_name)
    """
    from openai import OpenAI
    client = OpenAI(api_key=settings.OPENAI_API_KEY)

    system_prompt = (
        "You are a precise document assistant. "
        "Answer the user's question using ONLY the provided context. "
        "If the answer is not in the context, say: "
        "'I could not find this information in the provided documents.' "
        "Always cite the source document and chunk index when possible."
    )

    response = client.chat.completions.create(
        model=settings.OPENAI_CHAT_MODEL,
        temperature=0,          # Deterministic — reduces hallucination drift
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"},
        ],
    )

    answer = response.choices[0].message.content.strip()
    prompt_tokens = response.usage.prompt_tokens
    completion_tokens = response.usage.completion_tokens
    return answer, prompt_tokens, completion_tokens, settings.OPENAI_CHAT_MODEL


def _call_local_llm(question: str, context: str) -> Tuple[str, int, int, str]:
    """
    Local fallback: return the retrieved context as the 'answer'.
    This is useful for development without an OpenAI key.
    Production: replace with Ollama, vLLM, or Hugging Face Inference Endpoint.
    """
    answer = (
        "Based on the retrieved document excerpts:\n\n"
        + context
        + "\n\n[Note: This is a local mode response — no LLM generation performed. "
        "Set LLM_PROVIDER=openai and provide OPENAI_API_KEY for full generation.]"
    )
    # Rough token estimate (1 token ≈ 4 chars)
    prompt_tokens = len(context) // 4
    completion_tokens = len(answer) // 4
    return answer, prompt_tokens, completion_tokens, "local"


def _log_usage(
    db: Session,
    user_id: int,
    model: str,
    prompt_tokens: int,
    completion_tokens: int,
    latency_ms: float,
) -> None:
    """Persist LLM usage metrics to the database."""
    total = prompt_tokens + completion_tokens
    costs = TOKEN_COST.get(model, {"input": 0, "output": 0})
    cost = (prompt_tokens / 1000) * costs["input"] + (completion_tokens / 1000) * costs["output"]

    log = LLMUsageLog(
        user_id=user_id,
        model=model,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=total,
        latency_ms=latency_ms,
        estimated_cost_usd=round(cost, 6),
    )
    db.add(log)
    db.commit()


def run_rag_pipeline(
    db: Session,
    user_id: int,
    question: str,
    top_k: int = 5,
) -> QueryResponse:
    """
    Full RAG pipeline: embed → retrieve → generate → log → return.

    Args:
        db: SQLAlchemy session
        user_id: Authenticated user's ID
        question: User's natural language question
        top_k: Number of chunks to retrieve

    Returns:
        QueryResponse with answer and source references.
    """
    logger.info(f"RAG pipeline started | user={user_id} | question='{question[:80]}...'")

    # Step 1: Embed the question
    query_embedding = embedding_service.get_embeddings([question])[0]

    # Step 2: Retrieve top-K similar chunks
    chunks = similarity_search(db, query_embedding, top_k=top_k)

    if not chunks:
        logger.warning("No relevant chunks found. Returning empty answer.")
        return QueryResponse(
            question=question,
            answer="No relevant documents found. Please upload documents before querying.",
            sources=[],
        )

    # Step 3: Build context string
    context = _build_context(chunks)

    # Step 4: Generate answer (timed for latency logging)
    start_time = time.monotonic()

    if settings.LLM_PROVIDER == "openai" and settings.OPENAI_API_KEY:
        answer, prompt_tokens, completion_tokens, model = _call_openai(question, context)
    else:
        answer, prompt_tokens, completion_tokens, model = _call_local_llm(question, context)

    latency_ms = (time.monotonic() - start_time) * 1000
    logger.info(f"LLM call complete | model={model} | latency={latency_ms:.0f}ms | tokens={prompt_tokens + completion_tokens}")

    # Step 5: Build source references for the UI
    sources = []
    for chunk in chunks:
        # Get the filename from the document relationship
        filename = chunk.document.filename if chunk.document else f"doc_{chunk.document_id}"
        sources.append(SourceReference(
            chunk_id=chunk.id,
            document_id=chunk.document_id,
            filename=filename,
            chunk_index=chunk.chunk_index,
            content=chunk.content[:300] + "..." if len(chunk.content) > 300 else chunk.content,
        ))

    # Step 6: Log LLM usage
    _log_usage(db, user_id, model, prompt_tokens, completion_tokens, latency_ms)

    # Step 7: Save to query history
    history_entry = QueryHistory(
        user_id=user_id,
        question=question,
        answer=answer,
        source_chunks_json=json.dumps([s.model_dump() for s in sources]),
    )
    db.add(history_entry)
    db.commit()

    return QueryResponse(
        question=question,
        answer=answer,
        sources=sources,
        tokens_used=prompt_tokens + completion_tokens,
        model=model,
    )

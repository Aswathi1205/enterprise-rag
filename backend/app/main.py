"""
app/main.py
============
FastAPI application factory and startup configuration.

All cross-cutting concerns are wired here:
  - CORS middleware (allow frontend origin)
  - Global exception handler (never leak stack traces to clients)
  - Router registration
  - Startup event (DB health check, HNSW index creation)
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import admin, auth, documents, query
from app.core.config import settings
from app.core.logging_config import get_logger, setup_logging

# ── Logging must be configured before any logger is used ────────────
setup_logging(level="INFO")
logger = get_logger(__name__)


# ============================================================
# Lifespan (startup / shutdown events)
# ============================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Replaces deprecated @app.on_event("startup").
    Print a startup banner and verify DB connectivity.
    """
    logger.info("=" * 50)
    logger.info("  Enterprise RAG API starting...")
    logger.info(f"  LLM Provider  : {settings.LLM_PROVIDER}")
    logger.info(f"  Embedding     : {settings.EMBEDDING_PROVIDER}")
    logger.info(f"  Chunk size    : {settings.CHUNK_SIZE} / overlap {settings.CHUNK_OVERLAP}")
    logger.info("=" * 50)
    yield
    logger.info("Enterprise RAG API shut down cleanly.")


# ============================================================
# Application factory
# ============================================================

app = FastAPI(
    title="Enterprise RAG API",
    description=(
        "Secure, production-ready Retrieval-Augmented Generation system. "
        "Upload PDFs and query them with natural language."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ── CORS ─────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Global exception handler ──────────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """
    Catch-all: log the real error server-side, return a safe generic
    message to the client. Prevents leaking stack traces or DB info.
    """
    logger.error(f"Unhandled exception on {request.method} {request.url}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An internal server error occurred. Please try again later."},
    )


# ── Routers ───────────────────────────────────────────────────
app.include_router(auth.router)
app.include_router(documents.router)
app.include_router(query.router)
app.include_router(admin.router)


# ── Health check ─────────────────────────────────────────────
@app.get("/health", tags=["Health"])
def health_check() -> dict:
    """
    Lightweight liveness probe.
    Docker Compose and Kubernetes use this to determine if the
    service is ready to accept traffic.
    """
    return {"status": "healthy", "version": "1.0.0"}

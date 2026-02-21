"""
app/db/session.py
==================
SQLAlchemy engine and session factory.

WHY this pattern?
- SessionLocal is a factory (not a session itself) — each request gets
  its own session, preventing cross-request data contamination.
- Connection pooling is handled by SQLAlchemy (QueuePool by default).
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings

# pool_pre_ping: sends a cheap SELECT 1 to detect stale connections.
# This is critical in containerised environments where the DB may restart.
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=10,        # Concurrent connections in the pool
    max_overflow=20,     # Extra connections beyond pool_size (burst traffic)
    echo=False,          # Set to True to log all SQL — useful for debugging
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,     # Explicit flush control prevents surprising DB writes
    bind=engine,
)

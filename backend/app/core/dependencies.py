"""
app/core/dependencies.py
=========================
FastAPI dependency injection — shared across all route handlers.

Key pattern: dependencies flow inward (no circular imports).
  Route handler
    └── get_current_user (depends on db + token)
          └── get_db (depends on session engine)
"""
from typing import Generator

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.session import SessionLocal
from app.models.user import User, UserRole

# HTTPBearer reads the Authorization: Bearer <token> header
bearer_scheme = HTTPBearer(auto_error=True)


# ============================================================
# Database session
# ============================================================

def get_db() -> Generator[Session, None, None]:
    """
    Yields a database session for the duration of a request,
    then closes it — prevents connection leaks.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ============================================================
# Auth dependencies
# ============================================================

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """
    Dependency that validates the JWT and returns the authenticated User.
    Raises HTTP 401 if the token is missing, malformed, or expired.
    """
    token = credentials.credentials
    payload = decode_access_token(token)

    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = int(payload.get("sub", 0))
    user: User | None = db.query(User).filter(User.id == user_id).first()

    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """
    Dependency that additionally enforces the Admin role.
    Raises HTTP 403 if the user lacks admin privileges.
    """
    if current_user.role != UserRole.admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required.",
        )
    return current_user

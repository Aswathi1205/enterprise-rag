"""
app/core/security.py
====================
JWT token creation / verification and password hashing.

Design Decisions (interview-ready answers):
-------------------------------------------
1. bcrypt for passwords — adaptive, salted, OWASP recommended.
2. Two-token pattern: short-lived access token (30 min) + long-lived refresh
   token (7 days). Limits blast radius of a stolen access token.
3. Token payload keeps claims minimal (sub, role, type) — less data exposed.
"""
from datetime import datetime, timedelta, timezone
from typing import Optional

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings

# bcrypt is the industry standard for password hashing.
# Using deprecated="auto" means passlib will automatically migrate old hashes.
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ============================================================
# Password Utilities
# ============================================================

def hash_password(plain_password: str) -> str:
    """Return bcrypt hash of the plain-text password."""
    return pwd_context.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Constant-time comparison to prevent timing attacks."""
    return pwd_context.verify(plain_password, hashed_password)


# ============================================================
# JWT Utilities
# ============================================================

def _create_token(data: dict, expires_delta: timedelta) -> str:
    """Internal helper — creates a signed JWT with an expiry."""
    payload = data.copy()
    expire = datetime.now(timezone.utc) + expires_delta
    payload.update({"exp": expire})
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_access_token(user_id: int, role: str) -> str:
    """
    Short-lived access token (default 30 min).
    Carries: sub (user id), role, type=access.
    """
    return _create_token(
        data={"sub": str(user_id), "role": role, "type": "access"},
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )


def create_refresh_token(user_id: int) -> str:
    """
    Long-lived refresh token (default 7 days).
    Only carries sub — no role embedded (look it up fresh on refresh).
    """
    return _create_token(
        data={"sub": str(user_id), "type": "refresh"},
        expires_delta=timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )


def decode_access_token(token: str) -> Optional[dict]:
    """
    Decode and validate an access token.
    Returns the payload dict or None if invalid / expired.
    """
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
        if payload.get("type") != "access":
            return None
        return payload
    except JWTError:
        return None


def decode_refresh_token(token: str) -> Optional[dict]:
    """Decode and validate a refresh token."""
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
        if payload.get("type") != "refresh":
            return None
        return payload
    except JWTError:
        return None

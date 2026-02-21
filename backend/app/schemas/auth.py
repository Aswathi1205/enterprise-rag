"""
app/schemas/auth.py
====================
Pydantic request/response schemas for authentication endpoints.

Pydantic validates inputs at the HTTP boundary — cheaper than
letting bad data reach the DB layer. Using strict email type
ensures we don't store garbage in the users table.
"""
from pydantic import BaseModel, EmailStr, field_validator
import re


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    role: str = "user"   # Users self-select; Admin is set by another admin

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        """
        Minimum security requirements — fail fast with a clear message.
        Production: use a dedicated password strength library (zxcvbn).
        """
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters.")
        if not re.search(r"[A-Z]", v):
            raise ValueError("Password must contain at least one uppercase letter.")
        if not re.search(r"\d", v):
            raise ValueError("Password must contain at least one digit.")
        return v

    @field_validator("role")
    @classmethod
    def valid_role(cls, v: str) -> str:
        if v not in ("admin", "user"):
            raise ValueError("Role must be 'admin' or 'user'.")
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


class UserResponse(BaseModel):
    id: int
    email: str
    role: str
    is_active: bool

    model_config = {"from_attributes": True}  # Enables ORM mode (replaces orm_mode in Pydantic v2)

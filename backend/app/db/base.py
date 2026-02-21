"""
app/db/base.py
===============
SQLAlchemy declarative base.
NOTE: Do NOT import models here — models import Base from this module,
so importing them here creates a circular dependency.
Models are registered for Alembic in alembic/env.py instead.
"""
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Common base class for all ORM models."""
    pass

"""API package init — registers all routers for easy central import."""
from app.api import admin, auth, documents, query  # noqa: F401

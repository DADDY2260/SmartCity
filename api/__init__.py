"""
API package for CNM Project
Contains FastAPI application, routes, and API endpoints
"""

from .app import app
from .routes import router as api_router

__all__ = ['app', 'api_router'] 
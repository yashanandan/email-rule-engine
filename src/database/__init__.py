"""Database package for email storage."""

from .models import Email, Base
from .connection import DatabaseConnection, get_session

__all__ = ["Email", "Base", "DatabaseConnection", "get_session"]

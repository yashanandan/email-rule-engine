"""Database connection management."""

import os
from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from .models import Base


class DatabaseConnection:
    """Manages SQLite database connections."""

    def __init__(self, db_path: str | None = None):
        """
        Initialize database connection.

        Args:
            db_path: Path to SQLite database file. Defaults to 'emails.db' in current directory.
        """
        self.db_path = db_path or os.getenv("DATABASE_PATH", "emails.db")
        self.engine = create_engine(f"sqlite:///{self.db_path}", echo=False)
        self.SessionLocal = sessionmaker(bind=self.engine)

    def create_tables(self) -> None:
        """Create all database tables."""
        Base.metadata.create_all(self.engine)

    def drop_tables(self) -> None:
        """Drop all database tables."""
        Base.metadata.drop_all(self.engine)

    def get_session(self) -> Session:
        """Get a new database session."""
        return self.SessionLocal()

    @contextmanager
    def session_scope(self) -> Generator[Session, None, None]:
        """
        Provide a transactional scope around a series of operations.

        Yields:
            Database session.
        """
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()


# Global database connection instance
_db_connection: DatabaseConnection | None = None


def get_db_connection(db_path: str | None = None) -> DatabaseConnection:
    """
    Get or create the global database connection.

    Args:
        db_path: Optional path to database file.

    Returns:
        DatabaseConnection instance.
    """
    global _db_connection
    if _db_connection is None:
        _db_connection = DatabaseConnection(db_path)
    return _db_connection


def get_session() -> Session:
    """
    Get a database session from the global connection.

    Returns:
        Database session.
    """
    return get_db_connection().get_session()

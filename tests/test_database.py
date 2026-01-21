"""Unit tests for database models and connection."""

import os
import tempfile
from datetime import datetime, timedelta, timezone

import pytest

from src.database import DatabaseConnection, Email, Base


class TestDatabaseConnection:
    """Tests for DatabaseConnection class."""

    def setup_method(self):
        """Set up test fixtures."""
        # Create a temporary database file
        self.temp_fd, self.temp_path = tempfile.mkstemp(suffix=".db")
        self.db = DatabaseConnection(self.temp_path)
        self.db.create_tables()

    def teardown_method(self):
        """Clean up test fixtures."""
        os.close(self.temp_fd)
        os.unlink(self.temp_path)

    def test_create_tables(self):
        """Test that tables are created successfully."""
        # Tables should already be created in setup
        with self.db.session_scope() as session:
            # This should not raise an error
            result = session.query(Email).all()
            assert result == []

    def test_drop_tables(self):
        """Test that tables can be dropped."""
        self.db.drop_tables()
        # Recreate for other tests
        self.db.create_tables()

    def test_session_scope_commits_on_success(self):
        """Test that session_scope commits changes on success."""
        with self.db.session_scope() as session:
            email = Email(
                message_id="test123",
                provider="gmail",
                sender="test@example.com",
                subject="Test Subject",
                received_date=datetime.now(timezone.utc),
            )
            session.add(email)

        # Verify email was committed
        with self.db.session_scope() as session:
            result = session.query(Email).filter_by(message_id="test123").first()
            assert result is not None
            assert result.sender == "test@example.com"

    def test_session_scope_rollback_on_error(self):
        """Test that session_scope rolls back on error."""
        try:
            with self.db.session_scope() as session:
                email = Email(
                    message_id="test456",
                    provider="gmail",
                    sender="test@example.com",
                    subject="Test Subject",
                    received_date=datetime.now(timezone.utc),
                )
                session.add(email)
                raise ValueError("Simulated error")
        except ValueError:
            pass

        # Verify email was not committed
        with self.db.session_scope() as session:
            result = session.query(Email).filter_by(message_id="test456").first()
            assert result is None


class TestEmailModel:
    """Tests for Email model."""

    def setup_method(self):
        """Set up test fixtures."""
        self.temp_fd, self.temp_path = tempfile.mkstemp(suffix=".db")
        self.db = DatabaseConnection(self.temp_path)
        self.db.create_tables()

    def teardown_method(self):
        """Clean up test fixtures."""
        os.close(self.temp_fd)
        os.unlink(self.temp_path)

    def test_create_email(self):
        """Test creating an email record."""
        with self.db.session_scope() as session:
            email = Email(
                message_id="msg001",
                provider="gmail",
                sender="sender@example.com",
                recipient="recipient@example.com",
                subject="Hello World",
                body="This is a test email.",
                snippet="This is a test...",
                received_date=datetime(2024, 1, 15, 10, 30, 0),
                is_read=False,
                labels="INBOX,UNREAD",
                folder="INBOX",
            )
            session.add(email)

        with self.db.session_scope() as session:
            result = session.query(Email).filter_by(message_id="msg001").first()
            assert result is not None
            assert result.provider == "gmail"
            assert result.sender == "sender@example.com"
            assert result.recipient == "recipient@example.com"
            assert result.subject == "Hello World"
            assert result.is_read is False
            assert result.folder == "INBOX"

    def test_email_unique_message_id(self):
        """Test that message_id must be unique."""
        with self.db.session_scope() as session:
            email1 = Email(
                message_id="unique001",
                provider="gmail",
                sender="test@example.com",
                received_date=datetime.now(timezone.utc),
            )
            session.add(email1)

        with pytest.raises(Exception):  # IntegrityError
            with self.db.session_scope() as session:
                email2 = Email(
                    message_id="unique001",  # Duplicate
                    provider="gmail",
                    sender="test2@example.com",
                    received_date=datetime.now(timezone.utc),
                )
                session.add(email2)

    def test_email_to_dict(self):
        """Test email to_dict method."""
        now = datetime.now(timezone.utc)
        email = Email(
            id=1,
            message_id="dict001",
            provider="outlook",
            sender="sender@example.com",
            recipient="recipient@example.com",
            subject="Test Dict",
            body="Body content",
            snippet="Snippet...",
            received_date=now,
            is_read=True,
            labels="INBOX",
            folder="INBOX",
            created_at=now,
            updated_at=now,
        )

        result = email.to_dict()

        assert result["id"] == 1
        assert result["message_id"] == "dict001"
        assert result["provider"] == "outlook"
        assert result["sender"] == "sender@example.com"
        assert result["is_read"] is True
        assert result["received_date"] == now.isoformat()

    def test_email_repr(self):
        """Test email __repr__ method."""
        email = Email(
            id=1,
            message_id="repr001",
            provider="gmail",
            sender="test@example.com",
            subject="A very long subject that should be truncated",
            received_date=datetime.now(timezone.utc),
        )

        repr_str = repr(email)
        assert "Email" in repr_str
        assert "id=1" in repr_str
        assert "test@example.com" in repr_str

    def test_email_optional_fields(self):
        """Test email with minimal required fields."""
        with self.db.session_scope() as session:
            email = Email(
                message_id="minimal001",
                provider="yahoo",
                sender="sender@yahoo.com",
                received_date=datetime.now(timezone.utc),
            )
            session.add(email)

        with self.db.session_scope() as session:
            result = session.query(Email).filter_by(message_id="minimal001").first()
            assert result is not None
            assert result.subject is None
            assert result.body is None
            assert result.recipient is None

    def test_email_update(self):
        """Test updating an email record."""
        with self.db.session_scope() as session:
            email = Email(
                message_id="update001",
                provider="gmail",
                sender="test@example.com",
                received_date=datetime.now(timezone.utc),
                is_read=False,
            )
            session.add(email)

        with self.db.session_scope() as session:
            email = session.query(Email).filter_by(message_id="update001").first()
            email.is_read = True
            email.folder = "ARCHIVE"

        with self.db.session_scope() as session:
            result = session.query(Email).filter_by(message_id="update001").first()
            assert result.is_read is True
            assert result.folder == "ARCHIVE"

    def test_email_query_by_date(self):
        """Test querying emails by date."""
        now = datetime.now(timezone.utc)
        old_date = now - timedelta(days=30)

        with self.db.session_scope() as session:
            session.add(Email(
                message_id="old001",
                provider="gmail",
                sender="old@example.com",
                received_date=old_date,
            ))
            session.add(Email(
                message_id="new001",
                provider="gmail",
                sender="new@example.com",
                received_date=now,
            ))

        with self.db.session_scope() as session:
            week_ago = now - timedelta(days=7)
            recent_emails = (
                session.query(Email)
                .filter(Email.received_date > week_ago)
                .all()
            )
            assert len(recent_emails) == 1
            assert recent_emails[0].message_id == "new001"

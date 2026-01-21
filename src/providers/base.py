"""Base email provider abstract class."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass
class EmailData:
    """Data class representing email data from provider."""

    message_id: str
    sender: str
    recipient: str | None
    subject: str | None
    body: str | None
    snippet: str | None
    received_date: datetime
    is_read: bool
    labels: list[str] | None
    folder: str
    raw_data: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "message_id": self.message_id,
            "sender": self.sender,
            "recipient": self.recipient,
            "subject": self.subject,
            "body": self.body,
            "snippet": self.snippet,
            "received_date": self.received_date.isoformat() if self.received_date else None,
            "is_read": self.is_read,
            "labels": self.labels,
            "folder": self.folder,
        }


class BaseEmailProvider(ABC):
    """Abstract base class for email providers."""

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Return the name of the email provider."""
        pass

    @abstractmethod
    def authenticate(self) -> bool:
        """
        Authenticate with the email provider using OAuth.

        Returns:
            True if authentication successful, False otherwise.
        """
        pass

    @abstractmethod
    def is_authenticated(self) -> bool:
        """
        Check if currently authenticated.

        Returns:
            True if authenticated, False otherwise.
        """
        pass

    @abstractmethod
    def fetch_emails(
        self,
        max_results: int = 100,
        query: str | None = None,
        folder: str = "INBOX",
    ) -> list[EmailData]:
        """
        Fetch emails from the provider.

        Args:
            max_results: Maximum number of emails to fetch.
            query: Optional search query to filter emails.
            folder: Folder/label to fetch from (default: INBOX).

        Returns:
            List of EmailData objects.
        """
        pass

    @abstractmethod
    def get_email(self, message_id: str) -> EmailData | None:
        """
        Get a single email by ID.

        Args:
            message_id: The message ID to fetch.

        Returns:
            EmailData if found, None otherwise.
        """
        pass

    @abstractmethod
    def mark_as_read(self, message_id: str) -> bool:
        """
        Mark an email as read.

        Args:
            message_id: The message ID to mark as read.

        Returns:
            True if successful, False otherwise.
        """
        pass

    @abstractmethod
    def mark_as_unread(self, message_id: str) -> bool:
        """
        Mark an email as unread.

        Args:
            message_id: The message ID to mark as unread.

        Returns:
            True if successful, False otherwise.
        """
        pass

    @abstractmethod
    def move_to_inbox(self, message_id: str) -> bool:
        """
        Move an email to inbox.

        Args:
            message_id: The message ID to move.

        Returns:
            True if successful, False otherwise.
        """
        pass

    @abstractmethod
    def move_to_bin(self, message_id: str) -> bool:
        """
        Move an email to bin/trash.

        Args:
            message_id: The message ID to move.

        Returns:
            True if successful, False otherwise.
        """
        pass

    @abstractmethod
    def revoke_authentication(self) -> bool:
        """
        Revoke OAuth authentication.

        Returns:
            True if successful, False otherwise.
        """
        pass

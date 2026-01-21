"""Unit tests for Gmail provider."""

import base64
import json
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch, PropertyMock

import pytest

from src.providers.gmail import GmailProvider, parse_gmail_message, parse_gmail_messages
from src.providers.gmail.auth import GmailAuthenticator, SCOPES
from src.providers.base import EmailData


class TestGmailParser:
    """Tests for Gmail message parser."""

    def create_mock_message(
        self,
        message_id: str = "msg123",
        sender: str = "sender@example.com",
        recipient: str = "recipient@example.com",
        subject: str = "Test Subject",
        body: str = "Test body content",
        snippet: str = "Test snippet...",
        labels: list[str] = None,
        internal_date: str = "1704067200000",  # 2024-01-01 00:00:00 UTC
    ) -> dict:
        """Create a mock Gmail message."""
        if labels is None:
            labels = ["INBOX", "UNREAD"]

        # Encode body as base64
        encoded_body = base64.urlsafe_b64encode(body.encode()).decode()

        return {
            "id": message_id,
            "threadId": "thread123",
            "labelIds": labels,
            "snippet": snippet,
            "internalDate": internal_date,
            "payload": {
                "headers": [
                    {"name": "From", "value": sender},
                    {"name": "To", "value": recipient},
                    {"name": "Subject", "value": subject},
                    {"name": "Date", "value": "Mon, 01 Jan 2024 00:00:00 +0000"},
                ],
                "body": {"data": encoded_body},
            },
        }

    def test_parse_basic_message(self):
        """Test parsing a basic Gmail message."""
        message = self.create_mock_message()
        result = parse_gmail_message(message)

        assert isinstance(result, EmailData)
        assert result.message_id == "msg123"
        assert result.sender == "sender@example.com"
        assert result.recipient == "recipient@example.com"
        assert result.subject == "Test Subject"
        assert result.body == "Test body content"
        assert result.snippet == "Test snippet..."
        assert result.is_read is False  # UNREAD label present
        assert result.folder == "INBOX"

    def test_parse_read_message(self):
        """Test parsing a read message (no UNREAD label)."""
        message = self.create_mock_message(labels=["INBOX"])
        result = parse_gmail_message(message)

        assert result.is_read is True

    def test_parse_unread_message(self):
        """Test parsing an unread message."""
        message = self.create_mock_message(labels=["INBOX", "UNREAD"])
        result = parse_gmail_message(message)

        assert result.is_read is False

    def test_parse_trash_folder(self):
        """Test parsing message in trash."""
        message = self.create_mock_message(labels=["TRASH"])
        result = parse_gmail_message(message)

        assert result.folder == "TRASH"

    def test_parse_spam_folder(self):
        """Test parsing message in spam."""
        message = self.create_mock_message(labels=["SPAM"])
        result = parse_gmail_message(message)

        assert result.folder == "SPAM"

    def test_parse_sent_folder(self):
        """Test parsing message in sent."""
        message = self.create_mock_message(labels=["SENT"])
        result = parse_gmail_message(message)

        assert result.folder == "SENT"

    def test_parse_draft_folder(self):
        """Test parsing draft message."""
        message = self.create_mock_message(labels=["DRAFT"])
        result = parse_gmail_message(message)

        assert result.folder == "DRAFT"

    def test_parse_received_date(self):
        """Test parsing received date from internalDate."""
        # 1704067200000 = 2024-01-01 00:00:00 UTC
        message = self.create_mock_message(internal_date="1704067200000")
        result = parse_gmail_message(message)

        assert result.received_date.year == 2024
        assert result.received_date.month == 1
        assert result.received_date.day == 1

    def test_parse_multipart_message(self):
        """Test parsing multipart message."""
        body_text = "Plain text body"
        encoded_body = base64.urlsafe_b64encode(body_text.encode()).decode()

        message = {
            "id": "msg123",
            "labelIds": ["INBOX"],
            "snippet": "snippet",
            "internalDate": "1704067200000",
            "payload": {
                "headers": [
                    {"name": "From", "value": "sender@example.com"},
                ],
                "parts": [
                    {
                        "mimeType": "text/plain",
                        "body": {"data": encoded_body},
                    },
                    {
                        "mimeType": "text/html",
                        "body": {"data": base64.urlsafe_b64encode(b"<html>HTML</html>").decode()},
                    },
                ],
            },
        }

        result = parse_gmail_message(message)
        assert result.body == "Plain text body"

    def test_parse_multiple_messages(self):
        """Test parsing multiple messages."""
        messages = [
            self.create_mock_message(message_id="msg1"),
            self.create_mock_message(message_id="msg2"),
        ]

        results = parse_gmail_messages(messages)

        assert len(results) == 2
        assert results[0].message_id == "msg1"
        assert results[1].message_id == "msg2"

    def test_parse_message_with_missing_headers(self):
        """Test parsing message with missing headers."""
        message = {
            "id": "msg123",
            "labelIds": ["INBOX"],
            "snippet": "snippet",
            "internalDate": "1704067200000",
            "payload": {
                "headers": [],
                "body": {},
            },
        }

        result = parse_gmail_message(message)
        assert result.message_id == "msg123"
        assert result.sender == ""
        assert result.subject == ""


class TestGmailAuthenticator:
    """Tests for Gmail authenticator."""

    def test_authenticator_init_defaults(self):
        """Test authenticator initialization with defaults."""
        with patch.dict("os.environ", {}, clear=True):
            auth = GmailAuthenticator()
            assert auth.credentials_path == "credentials/gmail_credentials.json"
            assert auth.token_path == ".tokens/gmail_token.json"

    def test_authenticator_init_custom_paths(self):
        """Test authenticator initialization with custom paths."""
        auth = GmailAuthenticator(
            credentials_path="/custom/creds.json",
            token_path="/custom/token.json",
        )
        assert auth.credentials_path == "/custom/creds.json"
        assert auth.token_path == "/custom/token.json"

    def test_authenticator_init_from_env(self):
        """Test authenticator initialization from environment variables."""
        with patch.dict("os.environ", {
            "GMAIL_CREDENTIALS_PATH": "/env/creds.json",
            "GMAIL_TOKEN_PATH": "/env/token.json",
        }):
            auth = GmailAuthenticator()
            assert auth.credentials_path == "/env/creds.json"
            assert auth.token_path == "/env/token.json"

    def test_is_authenticated_false_initially(self):
        """Test is_authenticated returns False initially."""
        auth = GmailAuthenticator()
        assert auth.is_authenticated() is False

    def test_credentials_none_initially(self):
        """Test credentials are None initially."""
        auth = GmailAuthenticator()
        assert auth.credentials is None


class TestGmailProvider:
    """Tests for Gmail provider."""

    def test_provider_name(self):
        """Test provider name property."""
        provider = GmailProvider()
        assert provider.provider_name == "gmail"

    def test_is_authenticated_false_initially(self):
        """Test is_authenticated returns False initially."""
        provider = GmailProvider()
        assert provider.is_authenticated() is False

    def test_fetch_emails_not_authenticated(self):
        """Test fetch_emails returns empty when not authenticated."""
        provider = GmailProvider()
        result = provider.fetch_emails()
        assert result == []

    def test_get_email_not_authenticated(self):
        """Test get_email returns None when not authenticated."""
        provider = GmailProvider()
        result = provider.get_email("msg123")
        assert result is None

    def test_mark_as_read_not_authenticated(self):
        """Test mark_as_read returns False when not authenticated."""
        provider = GmailProvider()
        result = provider.mark_as_read("msg123")
        assert result is False

    def test_mark_as_unread_not_authenticated(self):
        """Test mark_as_unread returns False when not authenticated."""
        provider = GmailProvider()
        result = provider.mark_as_unread("msg123")
        assert result is False

    def test_move_to_inbox_not_authenticated(self):
        """Test move_to_inbox returns False when not authenticated."""
        provider = GmailProvider()
        result = provider.move_to_inbox("msg123")
        assert result is False

    def test_move_to_bin_not_authenticated(self):
        """Test move_to_bin returns False when not authenticated."""
        provider = GmailProvider()
        result = provider.move_to_bin("msg123")
        assert result is False

    @patch("src.providers.gmail.provider.build")
    def test_authenticate_success(self, mock_build):
        """Test successful authentication."""
        provider = GmailProvider()
        
        # Mock the authenticator
        provider._authenticator._credentials = MagicMock()
        provider._authenticator._credentials.valid = True
        with patch.object(provider._authenticator, "authenticate", return_value=True):
            mock_build.return_value = MagicMock()
            result = provider.authenticate()
            assert result is True
            assert provider._service is not None

    @patch("src.providers.gmail.provider.build")
    def test_authenticate_failure(self, mock_build):
        """Test failed authentication."""
        provider = GmailProvider()
        
        # Mock the authenticator to fail
        with patch.object(provider._authenticator, "authenticate", return_value=False):
            result = provider.authenticate()
            assert result is False

    @patch("src.providers.gmail.provider.build")
    def test_fetch_emails_success(self, mock_build):
        """Test successful email fetching."""
        provider = GmailProvider()
        
        # Setup mock service
        mock_service = MagicMock()
        mock_build.return_value = mock_service
        
        # Mock list response
        mock_service.users().messages().list().execute.return_value = {
            "messages": [{"id": "msg1"}, {"id": "msg2"}]
        }
        
        # Mock get response
        def mock_get_message(userId, id, format):
            mock = MagicMock()
            mock.execute.return_value = {
                "id": id,
                "labelIds": ["INBOX"],
                "snippet": "Test",
                "internalDate": "1704067200000",
                "payload": {
                    "headers": [{"name": "From", "value": "test@example.com"}],
                    "body": {},
                },
            }
            return mock
        
        mock_service.users().messages().get = mock_get_message
        
        # Authenticate
        provider._authenticator._credentials = MagicMock()
        provider._authenticator._credentials.valid = True
        with patch.object(provider._authenticator, "authenticate", return_value=True):
            provider.authenticate()
        
        # Fetch emails
        results = provider.fetch_emails(max_results=10)
        
        assert len(results) == 2
        assert results[0].message_id == "msg1"
        assert results[1].message_id == "msg2"

    @patch("src.providers.gmail.provider.build")
    def test_mark_as_read_success(self, mock_build):
        """Test successful mark as read."""
        provider = GmailProvider()
        
        # Setup mock service
        mock_service = MagicMock()
        mock_build.return_value = mock_service
        mock_service.users().messages().modify().execute.return_value = {}
        
        # Authenticate
        provider._authenticator._credentials = MagicMock()
        provider._authenticator._credentials.valid = True
        with patch.object(provider._authenticator, "authenticate", return_value=True):
            provider.authenticate()
        
        result = provider.mark_as_read("msg123")
        assert result is True
        
        # Verify the API was called with correct parameters
        mock_service.users().messages().modify.assert_called_with(
            userId="me",
            id="msg123",
            body={"addLabelIds": [], "removeLabelIds": ["UNREAD"]},
        )

    @patch("src.providers.gmail.provider.build")
    def test_mark_as_unread_success(self, mock_build):
        """Test successful mark as unread."""
        provider = GmailProvider()
        
        # Setup mock service
        mock_service = MagicMock()
        mock_build.return_value = mock_service
        mock_service.users().messages().modify().execute.return_value = {}
        
        # Authenticate
        provider._authenticator._credentials = MagicMock()
        provider._authenticator._credentials.valid = True
        with patch.object(provider._authenticator, "authenticate", return_value=True):
            provider.authenticate()
        
        result = provider.mark_as_unread("msg123")
        assert result is True
        
        # Verify the API was called with correct parameters
        mock_service.users().messages().modify.assert_called_with(
            userId="me",
            id="msg123",
            body={"addLabelIds": ["UNREAD"], "removeLabelIds": []},
        )

    @patch("src.providers.gmail.provider.build")
    def test_move_to_bin_success(self, mock_build):
        """Test successful move to bin."""
        provider = GmailProvider()
        
        # Setup mock service
        mock_service = MagicMock()
        mock_build.return_value = mock_service
        mock_service.users().messages().trash().execute.return_value = {}
        
        # Authenticate
        provider._authenticator._credentials = MagicMock()
        provider._authenticator._credentials.valid = True
        with patch.object(provider._authenticator, "authenticate", return_value=True):
            provider.authenticate()
        
        result = provider.move_to_bin("msg123")
        assert result is True
        
        # Verify the API was called
        mock_service.users().messages().trash.assert_called_with(
            userId="me", id="msg123"
        )

    @patch("src.providers.gmail.provider.build")
    def test_move_to_inbox_success(self, mock_build):
        """Test successful move to inbox."""
        provider = GmailProvider()
        
        # Setup mock service
        mock_service = MagicMock()
        mock_build.return_value = mock_service
        mock_service.users().messages().untrash().execute.return_value = {}
        mock_service.users().messages().modify().execute.return_value = {}
        
        # Authenticate
        provider._authenticator._credentials = MagicMock()
        provider._authenticator._credentials.valid = True
        with patch.object(provider._authenticator, "authenticate", return_value=True):
            provider.authenticate()
        
        result = provider.move_to_inbox("msg123")
        assert result is True

    def test_revoke_authentication(self):
        """Test revoking authentication."""
        provider = GmailProvider()
        
        with patch.object(provider._authenticator, "revoke", return_value=True):
            result = provider.revoke_authentication()
            assert result is True

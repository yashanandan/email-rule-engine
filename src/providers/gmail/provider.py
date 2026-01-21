"""Gmail email provider implementation."""

import logging
import time
from typing import Any

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from ..base import BaseEmailProvider, EmailData
from .auth import GmailAuthenticator
from .parser import parse_gmail_message

logger = logging.getLogger(__name__)

# Gmail label constants
LABEL_UNREAD = "UNREAD"
LABEL_INBOX = "INBOX"

# Gmail API limits
MAX_RESULTS_LIMIT = 500  # Gmail API maximum per request (pagination not implemented)


class GmailProvider(BaseEmailProvider):
    """Gmail email provider using the Gmail API."""

    def __init__(
        self,
        credentials_path: str | None = None,
        token_path: str | None = None,
    ):
        """
        Initialize the Gmail provider.

        Args:
            credentials_path: Path to OAuth credentials JSON file.
            token_path: Path to store/retrieve OAuth tokens.
        """
        self._authenticator = GmailAuthenticator(
            credentials_path=credentials_path,
            token_path=token_path,
        )
        self._service = None
        self._max_retries = 3
        self._retry_delay = 1.0  # seconds

    @property
    def provider_name(self) -> str:
        """Return the provider name."""
        return "gmail"

    def authenticate(self) -> bool:
        """
        Authenticate with Gmail using OAuth 2.0.

        Returns:
            True if authentication successful, False otherwise.
        """
        if not self._authenticator.authenticate():
            return False

        try:
            # Build the Gmail API service
            self._service = build(
                "gmail",
                "v1",
                credentials=self._authenticator.credentials,
            )
            logger.info("Gmail API service initialized")
            return True
        except Exception as e:
            logger.error(f"Failed to build Gmail service: {e}")
            return False

    def is_authenticated(self) -> bool:
        """
        Check if currently authenticated.

        Returns:
            True if authenticated, False otherwise.
        """
        return self._service is not None and self._authenticator.is_authenticated()

    def fetch_emails(
        self,
        max_results: int = 100,
        query: str | None = None,
        folder: str = "INBOX",
    ) -> list[EmailData]:
        """
        Fetch emails from Gmail.

        Args:
            max_results: Maximum number of emails to fetch.
            query: Gmail search query (e.g., "from:example@gmail.com").
            folder: Label/folder to fetch from (default: INBOX).

        Returns:
            List of EmailData objects.
        """
        if not self._service:
            logger.error("Not authenticated. Call authenticate() first.")
            return []

        # Cap max_results at provider limit
        if max_results > MAX_RESULTS_LIMIT:
            logger.warning(
                f"Requested {max_results} emails, but Gmail API limit is {MAX_RESULTS_LIMIT}. "
                f"Capping to {MAX_RESULTS_LIMIT}. Pagination is required to fetch more."
            )
            max_results = MAX_RESULTS_LIMIT

        try:
            # Build the query
            search_query = f"in:{folder}"
            if query:
                search_query = f"{search_query} {query}"

            # List messages
            results = self._execute_with_retry(
                self._service.users()
                .messages()
                .list(userId="me", q=search_query, maxResults=max_results)
            )

            messages = results.get("messages", [])
            if not messages:
                logger.info("No messages found")
                return []

            logger.info(f"Found {len(messages)} messages, fetching details...")

            # Fetch full message details
            email_list = []
            for msg in messages:
                try:
                    full_message = self._execute_with_retry(
                        self._service.users()
                        .messages()
                        .get(userId="me", id=msg["id"], format="full")
                    )
                    email_data = parse_gmail_message(full_message)
                    email_list.append(email_data)
                except HttpError as e:
                    if e.resp.status == 404:
                        logger.warning(f"Message {msg['id']} not found, skipping")
                    else:
                        raise

            logger.info(f"Fetched {len(email_list)} emails")
            return email_list

        except HttpError as e:
            logger.error(f"Gmail API error: {e}")
            return []
        except Exception as e:
            logger.error(f"Error fetching emails: {e}")
            return []

    def get_email(self, message_id: str) -> EmailData | None:
        """
        Get a single email by ID.

        Args:
            message_id: The Gmail message ID.

        Returns:
            EmailData if found, None otherwise.
        """
        if not self._service:
            logger.error("Not authenticated. Call authenticate() first.")
            return None

        try:
            message = self._execute_with_retry(
                self._service.users()
                .messages()
                .get(userId="me", id=message_id, format="full")
            )
            return parse_gmail_message(message)
        except HttpError as e:
            if e.resp.status == 404:
                logger.warning(f"Message {message_id} not found")
            else:
                logger.error(f"Gmail API error: {e}")
            return None
        except Exception as e:
            logger.error(f"Error getting email: {e}")
            return None

    def mark_as_read(self, message_id: str) -> bool:
        """
        Mark an email as read.

        Args:
            message_id: The Gmail message ID.

        Returns:
            True if successful, False otherwise.
        """
        return self._modify_labels(
            message_id, remove_labels=[LABEL_UNREAD], add_labels=[]
        )

    def mark_as_unread(self, message_id: str) -> bool:
        """
        Mark an email as unread.

        Args:
            message_id: The Gmail message ID.

        Returns:
            True if successful, False otherwise.
        """
        return self._modify_labels(
            message_id, remove_labels=[], add_labels=[LABEL_UNREAD]
        )

    def move_to_inbox(self, message_id: str) -> bool:
        """
        Move an email to inbox.

        Also untrashes the message if it was in trash.

        Args:
            message_id: The Gmail message ID.

        Returns:
            True if successful, False otherwise.
        """
        if not self._service:
            logger.error("Not authenticated. Call authenticate() first.")
            return False

        try:
            # First, try to untrash (in case it's in trash)
            try:
                self._execute_with_retry(
                    self._service.users()
                    .messages()
                    .untrash(userId="me", id=message_id)
                )
            except HttpError:
                # Message might not be in trash, that's OK
                pass

            # Add INBOX label
            return self._modify_labels(
                message_id, remove_labels=[], add_labels=[LABEL_INBOX]
            )
        except Exception as e:
            logger.error(f"Error moving to inbox: {e}")
            return False

    def move_to_bin(self, message_id: str) -> bool:
        """
        Move an email to trash/bin.

        Args:
            message_id: The Gmail message ID.

        Returns:
            True if successful, False otherwise.
        """
        if not self._service:
            logger.error("Not authenticated. Call authenticate() first.")
            return False

        try:
            self._execute_with_retry(
                self._service.users()
                .messages()
                .trash(userId="me", id=message_id)
            )
            logger.debug(f"Moved message {message_id} to trash")
            return True
        except HttpError as e:
            logger.error(f"Gmail API error moving to trash: {e}")
            return False
        except Exception as e:
            logger.error(f"Error moving to trash: {e}")
            return False

    def revoke_authentication(self) -> bool:
        """
        Revoke OAuth authentication.

        Returns:
            True if successful, False otherwise.
        """
        result = self._authenticator.revoke()
        if result:
            self._service = None
        return result

    def _modify_labels(
        self,
        message_id: str,
        add_labels: list[str],
        remove_labels: list[str],
    ) -> bool:
        """
        Modify labels on a message.

        Args:
            message_id: The Gmail message ID.
            add_labels: Labels to add.
            remove_labels: Labels to remove.

        Returns:
            True if successful, False otherwise.
        """
        if not self._service:
            logger.error("Not authenticated. Call authenticate() first.")
            return False

        try:
            body = {
                "addLabelIds": add_labels,
                "removeLabelIds": remove_labels,
            }
            self._execute_with_retry(
                self._service.users()
                .messages()
                .modify(userId="me", id=message_id, body=body)
            )
            logger.debug(
                f"Modified labels on {message_id}: +{add_labels} -{remove_labels}"
            )
            return True
        except HttpError as e:
            logger.error(f"Gmail API error modifying labels: {e}")
            return False
        except Exception as e:
            logger.error(f"Error modifying labels: {e}")
            return False

    def _execute_with_retry(self, request: Any) -> dict[str, Any]:
        """
        Execute a Gmail API request with exponential backoff retry.

        Args:
            request: The API request to execute.

        Returns:
            The API response.

        Raises:
            HttpError: If all retries fail.
        """
        for attempt in range(self._max_retries):
            try:
                return request.execute()
            except HttpError as e:
                if e.resp.status == 429:  # Rate limit
                    wait_time = self._retry_delay * (2**attempt)
                    logger.warning(
                        f"Rate limited, waiting {wait_time}s (attempt {attempt + 1}/{self._max_retries})"
                    )
                    time.sleep(wait_time)
                elif e.resp.status >= 500:  # Server error
                    wait_time = self._retry_delay * (2**attempt)
                    logger.warning(
                        f"Server error {e.resp.status}, retrying in {wait_time}s"
                    )
                    time.sleep(wait_time)
                else:
                    raise
        # Last attempt without catching
        return request.execute()

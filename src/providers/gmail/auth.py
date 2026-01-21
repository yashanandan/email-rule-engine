"""Gmail OAuth 2.0 authentication helpers."""

import json
import logging
import os
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

logger = logging.getLogger(__name__)

# Gmail API scopes
SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.modify",
]


class GmailAuthenticator:
    """Handles Gmail OAuth 2.0 authentication."""

    def __init__(
        self,
        credentials_path: str | None = None,
        token_path: str | None = None,
    ):
        """
        Initialize the authenticator.

        Args:
            credentials_path: Path to OAuth credentials JSON file.
            token_path: Path to store/retrieve OAuth tokens.
        """
        self.credentials_path = credentials_path or os.getenv(
            "GMAIL_CREDENTIALS_PATH", "credentials/gmail_credentials.json"
        )
        self.token_path = token_path or os.getenv(
            "GMAIL_TOKEN_PATH", ".tokens/gmail_token.json"
        )
        self._credentials: Credentials | None = None

    @property
    def credentials(self) -> Credentials | None:
        """Get the current credentials."""
        return self._credentials

    def authenticate(self) -> bool:
        """
        Perform OAuth 2.0 authentication.

        Flow:
        1. Check for existing token
        2. If token exists and is valid, use it
        3. If token is expired, refresh it
        4. If no token, initiate OAuth flow (opens browser)
        5. Save token for future use

        Returns:
            True if authentication successful, False otherwise.
        """
        try:
            # Try to load existing token
            if self._load_token():
                # Check if token needs refresh
                if self._credentials and self._credentials.expired and self._credentials.refresh_token:
                    logger.info("Token expired, refreshing...")
                    self._refresh_token()
                    self._save_token()
                return True

            # No valid token, need to authenticate
            logger.info("No valid token found, initiating OAuth flow...")
            return self._run_oauth_flow()

        except Exception as e:
            logger.error(f"Authentication failed: {e}")
            return False

    def _load_token(self) -> bool:
        """
        Load token from file.

        Returns:
            True if valid token loaded, False otherwise.
        """
        token_file = Path(self.token_path)
        if not token_file.exists():
            logger.debug(f"Token file not found: {self.token_path}")
            return False

        try:
            self._credentials = Credentials.from_authorized_user_file(
                str(token_file), SCOPES
            )
            if self._credentials and self._credentials.valid:
                logger.info("Loaded valid token from file")
                return True
            elif self._credentials and self._credentials.expired and self._credentials.refresh_token:
                # Token is expired but can be refreshed
                return True
            return False
        except Exception as e:
            logger.warning(f"Error loading token: {e}")
            return False

    def _save_token(self) -> None:
        """Save token to file."""
        if not self._credentials:
            return

        # Create directory if it doesn't exist
        token_file = Path(self.token_path)
        token_file.parent.mkdir(parents=True, exist_ok=True)

        with open(token_file, "w") as f:
            f.write(self._credentials.to_json())
        logger.debug(f"Token saved to {self.token_path}")

    def _refresh_token(self) -> bool:
        """
        Refresh the OAuth token.

        Returns:
            True if refresh successful, False otherwise.
        """
        if not self._credentials or not self._credentials.refresh_token:
            return False

        try:
            self._credentials.refresh(Request())
            logger.info("Token refreshed successfully")
            return True
        except Exception as e:
            logger.error(f"Token refresh failed: {e}")
            return False

    def _run_oauth_flow(self) -> bool:
        """
        Run the OAuth 2.0 flow (opens browser for user consent).

        Returns:
            True if flow completed successfully, False otherwise.
        """
        credentials_file = Path(self.credentials_path)
        if not credentials_file.exists():
            logger.error(
                f"Credentials file not found: {self.credentials_path}. "
                "Download it from Google Cloud Console."
            )
            return False

        try:
            flow = InstalledAppFlow.from_client_secrets_file(
                str(credentials_file), SCOPES
            )
            # Run local server for OAuth callback
            self._credentials = flow.run_local_server(
                port=0,  # Use any available port
                prompt="consent",
                authorization_prompt_message="Opening browser for Gmail authorization...",
                success_message="Authentication successful! You can close this window.",
            )
            self._save_token()
            logger.info("OAuth flow completed successfully")
            return True
        except Exception as e:
            logger.error(f"OAuth flow failed: {e}")
            return False

    def revoke(self) -> bool:
        """
        Revoke the OAuth token.

        Returns:
            True if revocation successful, False otherwise.
        """
        if not self._credentials:
            return True

        try:
            import requests
            requests.post(
                "https://oauth2.googleapis.com/revoke",
                params={"token": self._credentials.token},
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )

            # Delete token file
            token_file = Path(self.token_path)
            if token_file.exists():
                token_file.unlink()

            self._credentials = None
            logger.info("Token revoked successfully")
            return True
        except Exception as e:
            logger.error(f"Token revocation failed: {e}")
            return False

    def is_authenticated(self) -> bool:
        """
        Check if currently authenticated with valid credentials.

        Returns:
            True if authenticated, False otherwise.
        """
        return self._credentials is not None and self._credentials.valid

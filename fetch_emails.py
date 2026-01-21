#!/usr/bin/env python3
"""
Fetch Emails Script

This script authenticates with an email provider and fetches emails
to store in the local SQLite database.
"""

import argparse
import logging
import sys
from pathlib import Path

from src.database import DatabaseConnection, Email
from src.providers.base import BaseEmailProvider, EmailData
from src.utils import load_env

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def get_provider(provider_name: str) -> BaseEmailProvider:
    """
    Get the email provider instance based on name.

    Args:
        provider_name: Name of the provider (gmail, outlook, yahoo).

    Returns:
        Email provider instance.

    Raises:
        ValueError: If provider is not implemented.
    """
    provider_name = provider_name.lower()

    if provider_name == "gmail":
        try:
            from src.providers.gmail.provider import GmailProvider

            return GmailProvider()
        except ImportError:
            raise ValueError("Gmail provider is not implemented yet. See .spec/providers/GMAIL_SPEC.md")

    elif provider_name == "outlook":
        try:
            from src.providers.outlook.provider import OutlookProvider

            return OutlookProvider()
        except ImportError:
            raise ValueError("Outlook provider is not implemented yet. See .spec/providers/OUTLOOK_SPEC.md")

    elif provider_name == "yahoo":
        try:
            from src.providers.yahoo.provider import YahooProvider

            return YahooProvider()
        except ImportError:
            raise ValueError("Yahoo provider is not implemented yet. See .spec/providers/YAHOO_SPEC.md")

    else:
        raise ValueError(f"Unknown provider: {provider_name}. Supported: gmail, outlook, yahoo")


def save_emails_to_db(
    db: DatabaseConnection, emails: list[EmailData], provider_name: str
) -> int:
    """
    Save fetched emails to the database.

    Args:
        db: Database connection.
        emails: List of email data to save.
        provider_name: Name of the email provider.

    Returns:
        Number of emails saved.
    """
    saved_count = 0

    with db.session_scope() as session:
        for email_data in emails:
            # Check if email already exists
            existing = (
                session.query(Email)
                .filter_by(message_id=email_data.message_id)
                .first()
            )

            if existing:
                # Update existing email
                existing.is_read = email_data.is_read
                existing.labels = ",".join(email_data.labels) if email_data.labels else None
                existing.folder = email_data.folder
                logger.debug(f"Updated email: {email_data.message_id}")
            else:
                # Create new email
                email = Email(
                    message_id=email_data.message_id,
                    provider=provider_name,
                    sender=email_data.sender,
                    recipient=email_data.recipient,
                    subject=email_data.subject,
                    body=email_data.body,
                    snippet=email_data.snippet,
                    received_date=email_data.received_date,
                    is_read=email_data.is_read,
                    labels=",".join(email_data.labels) if email_data.labels else None,
                    folder=email_data.folder,
                )
                session.add(email)
                saved_count += 1
                logger.debug(f"Saved new email: {email_data.message_id}")

    return saved_count


def main() -> int:
    """Main entry point for the script."""
    parser = argparse.ArgumentParser(
        description="Fetch emails from an email provider and store them in the database."
    )
    parser.add_argument(
        "provider",
        choices=["gmail", "outlook", "yahoo"],
        help="Email provider to use",
    )
    parser.add_argument(
        "--max-results",
        type=int,
        default=100,
        help="Maximum number of emails to fetch (default: 100)",
    )
    parser.add_argument(
        "--query",
        type=str,
        default=None,
        help="Search query to filter emails",
    )
    parser.add_argument(
        "--folder",
        type=str,
        default="INBOX",
        help="Folder to fetch emails from (default: INBOX)",
    )
    parser.add_argument(
        "--db-path",
        type=str,
        default="emails.db",
        help="Path to SQLite database file (default: emails.db)",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose logging",
    )

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # Load environment variables
    load_env()

    try:
        # Get provider
        logger.info(f"Initializing {args.provider} provider...")
        provider = get_provider(args.provider)

        # Authenticate
        logger.info("Authenticating...")
        if not provider.authenticate():
            logger.error("Authentication failed")
            return 1

        logger.info("Authentication successful")

        # Initialize database
        logger.info(f"Initializing database at {args.db_path}...")
        db = DatabaseConnection(args.db_path)
        db.create_tables()

        # Fetch emails
        logger.info(
            f"Fetching up to {args.max_results} emails from {args.folder}..."
        )
        emails = provider.fetch_emails(
            max_results=args.max_results,
            query=args.query,
            folder=args.folder,
        )

        logger.info(f"Fetched {len(emails)} emails")

        # Save to database
        saved_count = save_emails_to_db(db, emails, args.provider)
        logger.info(f"Saved {saved_count} new emails to database")

        return 0

    except ValueError as e:
        logger.error(str(e))
        return 1
    except Exception as e:
        logger.error(f"An error occurred: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())

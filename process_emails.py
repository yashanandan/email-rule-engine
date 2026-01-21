#!/usr/bin/env python3
"""
Process Emails Script

This script processes emails from the database based on rules
defined in JSON files and performs actions using the email provider API.
"""

import argparse
import logging
import sys
from pathlib import Path

from src.database import DatabaseConnection, Email
from src.providers.base import BaseEmailProvider
from src.rules import RuleEngine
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


def get_emails_from_db(db: DatabaseConnection, provider_name: str) -> list[Email]:
    """
    Get emails from the database for a specific provider.

    Args:
        db: Database connection.
        provider_name: Name of the email provider.

    Returns:
        List of Email objects.
    """
    with db.session_scope() as session:
        emails = (
            session.query(Email)
            .filter_by(provider=provider_name)
            .order_by(Email.received_date.desc())
            .all()
        )
        # Detach from session so we can use them outside
        session.expunge_all()
        return emails


def main() -> int:
    """Main entry point for the script."""
    parser = argparse.ArgumentParser(
        description="Process emails based on rules defined in JSON files."
    )
    parser.add_argument(
        "provider",
        choices=["gmail", "outlook", "yahoo"],
        help="Email provider to use",
    )
    parser.add_argument(
        "--rules-dir",
        type=str,
        default="rules",
        help="Directory containing JSON rule files (default: rules)",
    )
    parser.add_argument(
        "--rules-file",
        type=str,
        default=None,
        help="Specific rule file to process (overrides --rules-dir)",
    )
    parser.add_argument(
        "--db-path",
        type=str,
        default="emails.db",
        help="Path to SQLite database file (default: emails.db)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Evaluate rules without executing actions",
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
        logger.info(f"Using database at {args.db_path}...")
        db = DatabaseConnection(args.db_path)

        # Get emails from database
        logger.info(f"Loading emails for {args.provider} from database...")
        emails = get_emails_from_db(db, args.provider)

        if not emails:
            logger.warning("No emails found in database. Run fetch_emails.py first.")
            return 0

        logger.info(f"Loaded {len(emails)} emails from database")

        # Initialize rule engine
        engine = RuleEngine(provider)

        # Load rules
        if args.rules_file:
            rules_path = Path(args.rules_file)
            if not rules_path.exists():
                logger.error(f"Rules file not found: {rules_path}")
                return 1
            rules = [engine.load_rule_from_file(rules_path)]
            logger.info(f"Loaded rule from {rules_path}")
        else:
            rules_dir = Path(args.rules_dir)
            if not rules_dir.exists():
                logger.error(f"Rules directory not found: {rules_dir}")
                logger.info("Create a 'rules' directory with JSON rule files.")
                return 1
            rules = engine.load_rules_from_directory(rules_dir)
            if not rules:
                logger.warning(f"No valid rule files found in {rules_dir}")
                return 0
            logger.info(f"Loaded {len(rules)} rule(s)")

        # Process emails
        total_executed = 0
        total_failed = 0

        for rule in rules:
            logger.info(f"\nProcessing rule: {rule.name}")
            logger.info(f"  Predicate: {rule.predicate.value} (conditions must match)")
            logger.info(f"  Conditions: {len(rule.conditions)}")
            logger.info(f"  Actions: {[a.action_type.value for a in rule.actions]}")

            for email in emails:
                if args.dry_run:
                    # Dry run - just evaluate without executing
                    matched = engine.evaluate_rule(email, rule)
                    if matched:
                        logger.info(
                            f"  Email {email.id} ('{email.subject[:30] if email.subject else 'No Subject'}...'): "
                            f"MATCHED - would execute {[a.action_type.value for a in rule.actions]}"
                        )
                else:
                    # Execute actions
                    result = engine.process_email(email, rule)
                    if result["executed"]:
                        total_executed += len(result["executed"])
                        logger.info(
                            f"  Email {email.id}: Executed {result['executed']}"
                        )
                    if result["failed"]:
                        total_failed += len(result["failed"])
                        logger.warning(
                            f"  Email {email.id}: Failed {result['failed']}"
                        )

        if args.dry_run:
            logger.info("\nDry run complete. No actions were executed.")
        else:
            logger.info(f"\nProcessing complete:")
            logger.info(f"  Actions executed: {total_executed}")
            logger.info(f"  Actions failed: {total_failed}")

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

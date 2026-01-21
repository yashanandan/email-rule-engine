"""Rule engine for processing emails based on rules."""

import json
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from ..database.models import Email
from ..providers.base import BaseEmailProvider
from .models import (
    Action,
    ActionType,
    Condition,
    DatePredicate,
    FieldName,
    Rule,
    RulePredicate,
    StringPredicate,
)

logger = logging.getLogger(__name__)


class RuleEngine:
    """Engine for processing email rules."""

    def __init__(self, provider: BaseEmailProvider):
        """
        Initialize rule engine.

        Args:
            provider: Email provider instance for performing actions.
        """
        self.provider = provider

    def load_rule_from_file(self, file_path: str | Path) -> Rule:
        """
        Load a rule from a JSON file.

        Args:
            file_path: Path to the JSON rule file.

        Returns:
            Rule parsed from the file.

        Raises:
            FileNotFoundError: If the file doesn't exist.
            json.JSONDecodeError: If the file contains invalid JSON.
        """
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Rule file not found: {file_path}")

        with open(path, "r") as f:
            data = json.load(f)

        return Rule.from_dict(data)

    def load_rules_from_directory(self, directory: str | Path) -> list[Rule]:
        """
        Load all rule files from a directory.

        Args:
            directory: Path to directory containing JSON rule files.

        Returns:
            List of Rules.
        """
        dir_path = Path(directory)
        if not dir_path.exists():
            raise FileNotFoundError(f"Rules directory not found: {directory}")

        rules = []
        for json_file in sorted(dir_path.glob("*.json")):
            try:
                rule = self.load_rule_from_file(json_file)
                rules.append(rule)
                logger.info(f"Loaded rule '{rule.name}' from {json_file}")
            except (json.JSONDecodeError, KeyError) as e:
                logger.error(f"Error loading rule from {json_file}: {e}")

        return rules

    def evaluate_condition(self, email: Email, condition: Condition) -> bool:
        """
        Evaluate a single condition against an email.

        Args:
            email: Email to evaluate.
            condition: Condition to check.

        Returns:
            True if condition matches, False otherwise.
        """
        # Get the field value from the email
        field_value = self._get_field_value(email, condition.field)

        if field_value is None:
            return False

        # Evaluate based on predicate type
        if isinstance(condition.predicate, StringPredicate):
            return self._evaluate_string_predicate(
                str(field_value), condition.predicate, str(condition.value)
            )
        elif isinstance(condition.predicate, DatePredicate):
            if not isinstance(field_value, datetime):
                return False
            return self._evaluate_date_predicate(
                field_value, condition.predicate, int(condition.value)
            )

        return False

    def _get_field_value(self, email: Email, field: FieldName) -> Any:
        """Get the value of a field from an email."""
        field_mapping = {
            FieldName.FROM: email.sender,
            FieldName.SUBJECT: email.subject,
            FieldName.MESSAGE: email.body,
            FieldName.RECEIVED_DATE: email.received_date,
        }
        return field_mapping.get(field)

    def _evaluate_string_predicate(
        self, value: str, predicate: StringPredicate, check_value: str
    ) -> bool:
        """Evaluate a string predicate."""
        value_lower = value.lower()
        check_lower = check_value.lower()

        match predicate:
            case StringPredicate.CONTAINS:
                return check_lower in value_lower
            case StringPredicate.DOES_NOT_CONTAIN:
                return check_lower not in value_lower
            case StringPredicate.EQUALS:
                return value_lower == check_lower
            case StringPredicate.DOES_NOT_EQUAL:
                return value_lower != check_lower
            case _:
                return False

    def _evaluate_date_predicate(
        self, value: datetime, predicate: DatePredicate, check_value: int
    ) -> bool:
        """Evaluate a date predicate."""
        now = datetime.now(timezone.utc)
        # Make value timezone-aware if it isn't
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        diff = now - value

        match predicate:
            case DatePredicate.LESS_THAN_DAYS:
                return diff < timedelta(days=check_value)
            case DatePredicate.GREATER_THAN_DAYS:
                return diff > timedelta(days=check_value)
            case DatePredicate.LESS_THAN_MONTHS:
                # Approximate months as 30 days
                return diff < timedelta(days=check_value * 30)
            case DatePredicate.GREATER_THAN_MONTHS:
                return diff > timedelta(days=check_value * 30)
            case _:
                return False

    def evaluate_rule(self, email: Email, rule: Rule) -> bool:
        """
        Evaluate a rule against an email.

        Args:
            email: Email to evaluate.
            rule: Rule to check.

        Returns:
            True if rule matches (based on predicate), False otherwise.
        """
        if not rule.conditions:
            return False

        if rule.predicate == RulePredicate.ALL:
            # All conditions must match
            return all(self.evaluate_condition(email, condition) for condition in rule.conditions)
        else:  # ANY
            # At least one condition must match
            return any(self.evaluate_condition(email, condition) for condition in rule.conditions)

    def execute_action(self, email: Email, action: Action) -> bool:
        """
        Execute an action on an email.

        Args:
            email: Email to act on.
            action: Action to execute.

        Returns:
            True if action was successful, False otherwise.
        """
        try:
            match action.action_type:
                case ActionType.MARK_AS_READ:
                    return self.provider.mark_as_read(email.message_id)
                case ActionType.MARK_AS_UNREAD:
                    return self.provider.mark_as_unread(email.message_id)
                case ActionType.MOVE_TO_INBOX:
                    return self.provider.move_to_inbox(email.message_id)
                case ActionType.MOVE_TO_BIN:
                    return self.provider.move_to_bin(email.message_id)
                case _:
                    logger.warning(f"Unknown action type: {action.action_type}")
                    return False
        except Exception as e:
            logger.error(f"Error executing action {action.action_type} on email {email.id}: {e}")
            return False

    def process_email(self, email: Email, rule: Rule) -> dict[str, list[ActionType]]:
        """
        Process an email against a rule and execute actions if conditions match.

        Args:
            email: Email to process.
            rule: Rule to apply.

        Returns:
            Dictionary with 'executed' and 'failed' action lists.
        """
        result = {"executed": [], "failed": []}

        # Evaluate rule
        if self.evaluate_rule(email, rule):
            # Execute all actions
            for action in rule.actions:
                if self.execute_action(email, action):
                    result["executed"].append(action.action_type)
                else:
                    result["failed"].append(action.action_type)

        return result

    def process_emails(
        self, emails: list[Email], rule: Rule
    ) -> dict[int, dict[str, list[ActionType]]]:
        """
        Process multiple emails against a rule.

        Args:
            emails: List of emails to process.
            rule: Rule to apply.

        Returns:
            Dictionary mapping email IDs to their processing results.
        """
        results = {}
        for email in emails:
            results[email.id] = self.process_email(email, rule)
            if results[email.id]["executed"]:
                logger.info(
                    f"Email {email.id}: Executed actions {results[email.id]['executed']}"
                )
        return results

    def process_emails_with_rules(
        self, emails: list[Email], rules: list[Rule]
    ) -> dict[int, dict[str, list[ActionType]]]:
        """
        Process multiple emails against multiple rules.

        Args:
            emails: List of emails to process.
            rules: List of rules to apply.

        Returns:
            Dictionary mapping email IDs to their processing results.
        """
        results = {}
        for email in emails:
            results[email.id] = {"executed": [], "failed": []}
            for rule in rules:
                rule_result = self.process_email(email, rule)
                results[email.id]["executed"].extend(rule_result["executed"])
                results[email.id]["failed"].extend(rule_result["failed"])
        return results

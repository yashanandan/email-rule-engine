"""Unit tests for rule models and engine."""

import json
import os
import tempfile
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

import pytest

from src.database.models import Email
from src.providers.base import BaseEmailProvider
from src.rules import (
    Action,
    ActionType,
    Condition,
    DatePredicate,
    FieldName,
    Rule,
    RuleEngine,
    RulePredicate,
    StringPredicate,
)


class MockEmailProvider(BaseEmailProvider):
    """Mock email provider for testing."""

    @property
    def provider_name(self) -> str:
        return "mock"

    def authenticate(self) -> bool:
        return True

    def is_authenticated(self) -> bool:
        return True

    def fetch_emails(self, max_results=100, query=None, folder="INBOX"):
        return []

    def get_email(self, message_id):
        return None

    def mark_as_read(self, message_id):
        return True

    def mark_as_unread(self, message_id):
        return True

    def move_to_inbox(self, message_id):
        return True

    def move_to_bin(self, message_id):
        return True

    def revoke_authentication(self):
        return True


class TestCondition:
    """Tests for Condition model."""

    def test_condition_string_predicate(self):
        """Test creating condition with string predicate."""
        condition = Condition(
            field=FieldName.SUBJECT,
            predicate=StringPredicate.CONTAINS,
            value="newsletter"
        )
        assert condition.field == FieldName.SUBJECT
        assert condition.predicate == StringPredicate.CONTAINS
        assert condition.value == "newsletter"

    def test_condition_date_predicate(self):
        """Test creating condition with date predicate."""
        condition = Condition(
            field=FieldName.RECEIVED_DATE,
            predicate=DatePredicate.GREATER_THAN_DAYS,
            value=30
        )
        assert condition.field == FieldName.RECEIVED_DATE
        assert condition.predicate == DatePredicate.GREATER_THAN_DAYS
        assert condition.value == 30

    def test_condition_to_dict(self):
        """Test condition serialization."""
        condition = Condition(
            field=FieldName.FROM,
            predicate=StringPredicate.EQUALS,
            value="test@example.com"
        )
        result = condition.to_dict()
        assert result == {
            "field": "from",
            "predicate": "equals",
            "value": "test@example.com"
        }

    def test_condition_from_dict_string(self):
        """Test condition deserialization for string field."""
        data = {
            "field": "subject",
            "predicate": "does_not_contain",
            "value": "spam"
        }
        condition = Condition.from_dict(data)
        assert condition.field == FieldName.SUBJECT
        assert condition.predicate == StringPredicate.DOES_NOT_CONTAIN
        assert condition.value == "spam"

    def test_condition_from_dict_date(self):
        """Test condition deserialization for date field."""
        data = {
            "field": "received_date",
            "predicate": "less_than_months",
            "value": 3
        }
        condition = Condition.from_dict(data)
        assert condition.field == FieldName.RECEIVED_DATE
        assert condition.predicate == DatePredicate.LESS_THAN_MONTHS
        assert condition.value == 3


class TestAction:
    """Tests for Action model."""

    def test_action_creation(self):
        """Test creating an action."""
        action = Action(action_type=ActionType.MARK_AS_READ)
        assert action.action_type == ActionType.MARK_AS_READ

    def test_action_to_dict(self):
        """Test action serialization."""
        action = Action(action_type=ActionType.MOVE_TO_BIN)
        result = action.to_dict()
        assert result == {"action_type": "move_to_bin"}

    def test_action_from_dict(self):
        """Test action deserialization."""
        data = {"action_type": "mark_as_unread"}
        action = Action.from_dict(data)
        assert action.action_type == ActionType.MARK_AS_UNREAD


class TestRule:
    """Tests for Rule model."""

    def test_rule_creation_with_any_predicate(self):
        """Test creating a rule with ANY predicate."""
        rule = Rule(
            name="Test Rule",
            predicate=RulePredicate.ANY,
            conditions=[
                Condition(FieldName.FROM, StringPredicate.CONTAINS, "test")
            ],
            actions=[
                Action(ActionType.MARK_AS_READ)
            ]
        )
        assert rule.name == "Test Rule"
        assert rule.predicate == RulePredicate.ANY
        assert len(rule.conditions) == 1
        assert len(rule.actions) == 1

    def test_rule_creation_with_all_predicate(self):
        """Test creating a rule with ALL predicate."""
        rule = Rule(
            name="Test Rule",
            predicate=RulePredicate.ALL,
            conditions=[
                Condition(FieldName.FROM, StringPredicate.CONTAINS, "test"),
                Condition(FieldName.SUBJECT, StringPredicate.CONTAINS, "important"),
            ],
            actions=[
                Action(ActionType.MARK_AS_UNREAD)
            ]
        )
        assert rule.predicate == RulePredicate.ALL
        assert len(rule.conditions) == 2

    def test_rule_to_dict(self):
        """Test rule serialization."""
        rule = Rule(
            name="Serialize Test",
            predicate=RulePredicate.ANY,
            conditions=[
                Condition(FieldName.SUBJECT, StringPredicate.EQUALS, "Test")
            ],
            actions=[
                Action(ActionType.MOVE_TO_INBOX)
            ]
        )
        result = rule.to_dict()
        assert result["name"] == "Serialize Test"
        assert result["predicate"] == "any"
        assert len(result["conditions"]) == 1
        assert len(result["actions"]) == 1

    def test_rule_from_dict(self):
        """Test rule deserialization."""
        data = {
            "name": "Deserialize Test",
            "predicate": "all",
            "conditions": [
                {"field": "message", "predicate": "contains", "value": "important"}
            ],
            "actions": [
                {"action_type": "mark_as_unread"}
            ]
        }
        rule = Rule.from_dict(data)
        assert rule.name == "Deserialize Test"
        assert rule.predicate == RulePredicate.ALL
        assert rule.conditions[0].field == FieldName.MESSAGE
        assert rule.actions[0].action_type == ActionType.MARK_AS_UNREAD


class TestRuleEngine:
    """Tests for RuleEngine."""

    def setup_method(self):
        """Set up test fixtures."""
        self.provider = MockEmailProvider()
        self.engine = RuleEngine(self.provider)

    def create_test_email(
        self,
        sender="test@example.com",
        subject="Test Subject",
        body="Test body content",
        received_date=None,
        is_read=False
    ):
        """Create a test email object."""
        if received_date is None:
            received_date = datetime.now(timezone.utc)
        return Email(
            id=1,
            message_id="test123",
            provider="mock",
            sender=sender,
            subject=subject,
            body=body,
            received_date=received_date,
            is_read=is_read,
        )

    # String predicate tests

    def test_evaluate_contains(self):
        """Test CONTAINS predicate."""
        email = self.create_test_email(subject="Newsletter from Company")
        condition = Condition(FieldName.SUBJECT, StringPredicate.CONTAINS, "newsletter")
        assert self.engine.evaluate_condition(email, condition) is True

    def test_evaluate_contains_case_insensitive(self):
        """Test CONTAINS is case insensitive."""
        email = self.create_test_email(subject="NEWSLETTER")
        condition = Condition(FieldName.SUBJECT, StringPredicate.CONTAINS, "newsletter")
        assert self.engine.evaluate_condition(email, condition) is True

    def test_evaluate_contains_negative(self):
        """Test CONTAINS returns False when not found."""
        email = self.create_test_email(subject="Regular email")
        condition = Condition(FieldName.SUBJECT, StringPredicate.CONTAINS, "newsletter")
        assert self.engine.evaluate_condition(email, condition) is False

    def test_evaluate_does_not_contain(self):
        """Test DOES_NOT_CONTAIN predicate."""
        email = self.create_test_email(subject="Regular email")
        condition = Condition(FieldName.SUBJECT, StringPredicate.DOES_NOT_CONTAIN, "spam")
        assert self.engine.evaluate_condition(email, condition) is True

    def test_evaluate_does_not_contain_negative(self):
        """Test DOES_NOT_CONTAIN returns False when found."""
        email = self.create_test_email(subject="This is spam")
        condition = Condition(FieldName.SUBJECT, StringPredicate.DOES_NOT_CONTAIN, "spam")
        assert self.engine.evaluate_condition(email, condition) is False

    def test_evaluate_equals(self):
        """Test EQUALS predicate."""
        email = self.create_test_email(sender="exact@example.com")
        condition = Condition(FieldName.FROM, StringPredicate.EQUALS, "exact@example.com")
        assert self.engine.evaluate_condition(email, condition) is True

    def test_evaluate_equals_case_insensitive(self):
        """Test EQUALS is case insensitive."""
        email = self.create_test_email(sender="EXACT@EXAMPLE.COM")
        condition = Condition(FieldName.FROM, StringPredicate.EQUALS, "exact@example.com")
        assert self.engine.evaluate_condition(email, condition) is True

    def test_evaluate_equals_negative(self):
        """Test EQUALS returns False for partial match."""
        email = self.create_test_email(sender="test@example.com")
        condition = Condition(FieldName.FROM, StringPredicate.EQUALS, "example.com")
        assert self.engine.evaluate_condition(email, condition) is False

    def test_evaluate_does_not_equal(self):
        """Test DOES_NOT_EQUAL predicate."""
        email = self.create_test_email(sender="other@example.com")
        condition = Condition(FieldName.FROM, StringPredicate.DOES_NOT_EQUAL, "test@example.com")
        assert self.engine.evaluate_condition(email, condition) is True

    # Date predicate tests

    def test_evaluate_less_than_days(self):
        """Test LESS_THAN_DAYS predicate."""
        recent_date = datetime.now(timezone.utc) - timedelta(days=2)
        email = self.create_test_email(received_date=recent_date)
        condition = Condition(FieldName.RECEIVED_DATE, DatePredicate.LESS_THAN_DAYS, 7)
        assert self.engine.evaluate_condition(email, condition) is True

    def test_evaluate_less_than_days_negative(self):
        """Test LESS_THAN_DAYS returns False for old emails."""
        old_date = datetime.now(timezone.utc) - timedelta(days=10)
        email = self.create_test_email(received_date=old_date)
        condition = Condition(FieldName.RECEIVED_DATE, DatePredicate.LESS_THAN_DAYS, 7)
        assert self.engine.evaluate_condition(email, condition) is False

    def test_evaluate_greater_than_days(self):
        """Test GREATER_THAN_DAYS predicate."""
        old_date = datetime.now(timezone.utc) - timedelta(days=10)
        email = self.create_test_email(received_date=old_date)
        condition = Condition(FieldName.RECEIVED_DATE, DatePredicate.GREATER_THAN_DAYS, 7)
        assert self.engine.evaluate_condition(email, condition) is True

    def test_evaluate_less_than_months(self):
        """Test LESS_THAN_MONTHS predicate."""
        recent_date = datetime.now(timezone.utc) - timedelta(days=15)
        email = self.create_test_email(received_date=recent_date)
        condition = Condition(FieldName.RECEIVED_DATE, DatePredicate.LESS_THAN_MONTHS, 1)
        assert self.engine.evaluate_condition(email, condition) is True

    def test_evaluate_greater_than_months(self):
        """Test GREATER_THAN_MONTHS predicate."""
        old_date = datetime.now(timezone.utc) - timedelta(days=60)
        email = self.create_test_email(received_date=old_date)
        condition = Condition(FieldName.RECEIVED_DATE, DatePredicate.GREATER_THAN_MONTHS, 1)
        assert self.engine.evaluate_condition(email, condition) is True

    # Field type tests

    def test_evaluate_from_field(self):
        """Test FROM field evaluation."""
        email = self.create_test_email(sender="important@company.com")
        condition = Condition(FieldName.FROM, StringPredicate.CONTAINS, "company.com")
        assert self.engine.evaluate_condition(email, condition) is True

    def test_evaluate_message_field(self):
        """Test MESSAGE field evaluation."""
        email = self.create_test_email(body="This email contains important information")
        condition = Condition(FieldName.MESSAGE, StringPredicate.CONTAINS, "important")
        assert self.engine.evaluate_condition(email, condition) is True

    def test_evaluate_none_field(self):
        """Test evaluation with None field value."""
        email = self.create_test_email(body=None)
        condition = Condition(FieldName.MESSAGE, StringPredicate.CONTAINS, "test")
        assert self.engine.evaluate_condition(email, condition) is False

    # Rule evaluation tests

    def test_evaluate_rule_all_predicate_all_match(self):
        """Test rule with ALL predicate when all conditions match."""
        email = self.create_test_email(
            sender="newsletter@example.com",
            subject="Weekly Newsletter"
        )
        rule = Rule(
            name="Newsletter Rule",
            predicate=RulePredicate.ALL,
            conditions=[
                Condition(FieldName.FROM, StringPredicate.CONTAINS, "newsletter"),
                Condition(FieldName.SUBJECT, StringPredicate.CONTAINS, "newsletter"),
            ],
            actions=[Action(ActionType.MARK_AS_READ)]
        )
        assert self.engine.evaluate_rule(email, rule) is True

    def test_evaluate_rule_all_predicate_partial_match(self):
        """Test rule with ALL predicate when only some conditions match."""
        email = self.create_test_email(
            sender="other@example.com",
            subject="Weekly Newsletter"
        )
        rule = Rule(
            name="Newsletter Rule",
            predicate=RulePredicate.ALL,
            conditions=[
                Condition(FieldName.FROM, StringPredicate.CONTAINS, "newsletter"),
                Condition(FieldName.SUBJECT, StringPredicate.CONTAINS, "newsletter"),
            ],
            actions=[Action(ActionType.MARK_AS_READ)]
        )
        assert self.engine.evaluate_rule(email, rule) is False

    def test_evaluate_rule_any_predicate_one_match(self):
        """Test rule with ANY predicate when one condition matches."""
        email = self.create_test_email(
            sender="other@example.com",
            subject="Weekly Newsletter"
        )
        rule = Rule(
            name="Newsletter Rule",
            predicate=RulePredicate.ANY,
            conditions=[
                Condition(FieldName.FROM, StringPredicate.CONTAINS, "newsletter"),
                Condition(FieldName.SUBJECT, StringPredicate.CONTAINS, "newsletter"),
            ],
            actions=[Action(ActionType.MARK_AS_READ)]
        )
        assert self.engine.evaluate_rule(email, rule) is True

    def test_evaluate_rule_any_predicate_no_match(self):
        """Test rule with ANY predicate when no conditions match."""
        email = self.create_test_email(
            sender="other@example.com",
            subject="Regular Email"
        )
        rule = Rule(
            name="Newsletter Rule",
            predicate=RulePredicate.ANY,
            conditions=[
                Condition(FieldName.FROM, StringPredicate.CONTAINS, "newsletter"),
                Condition(FieldName.SUBJECT, StringPredicate.CONTAINS, "newsletter"),
            ],
            actions=[Action(ActionType.MARK_AS_READ)]
        )
        assert self.engine.evaluate_rule(email, rule) is False

    def test_evaluate_rule_no_conditions(self):
        """Test rule evaluation with no conditions."""
        email = self.create_test_email()
        rule = Rule(
            name="Empty Rule",
            predicate=RulePredicate.ANY,
            conditions=[],
            actions=[]
        )
        assert self.engine.evaluate_rule(email, rule) is False

    # Action execution tests

    def test_execute_mark_as_read(self):
        """Test executing mark as read action."""
        email = self.create_test_email()
        action = Action(ActionType.MARK_AS_READ)
        result = self.engine.execute_action(email, action)
        assert result is True

    def test_execute_mark_as_unread(self):
        """Test executing mark as unread action."""
        email = self.create_test_email()
        action = Action(ActionType.MARK_AS_UNREAD)
        result = self.engine.execute_action(email, action)
        assert result is True

    def test_execute_move_to_inbox(self):
        """Test executing move to inbox action."""
        email = self.create_test_email()
        action = Action(ActionType.MOVE_TO_INBOX)
        result = self.engine.execute_action(email, action)
        assert result is True

    def test_execute_move_to_bin(self):
        """Test executing move to bin action."""
        email = self.create_test_email()
        action = Action(ActionType.MOVE_TO_BIN)
        result = self.engine.execute_action(email, action)
        assert result is True

    # File loading tests

    def test_load_rule_from_file(self):
        """Test loading a rule from a JSON file."""
        rule_data = {
            "name": "Test Rule",
            "predicate": "any",
            "conditions": [
                {"field": "subject", "predicate": "contains", "value": "test"}
            ],
            "actions": [
                {"action_type": "mark_as_read"}
            ]
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(rule_data, f)
            temp_path = f.name

        try:
            rule = self.engine.load_rule_from_file(temp_path)
            assert rule.name == "Test Rule"
            assert rule.predicate == RulePredicate.ANY
            assert len(rule.conditions) == 1
            assert len(rule.actions) == 1
        finally:
            os.unlink(temp_path)

    def test_load_rule_from_nonexistent_file(self):
        """Test loading rule from non-existent file."""
        with pytest.raises(FileNotFoundError):
            self.engine.load_rule_from_file("/nonexistent/path/rule.json")

    def test_load_rules_from_directory(self):
        """Test loading multiple rule files from directory."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create two rule files
            for i in range(2):
                rule_data = {
                    "name": f"Rule {i}",
                    "predicate": "any",
                    "conditions": [],
                    "actions": []
                }
                with open(os.path.join(temp_dir, f"rule{i}.json"), 'w') as f:
                    json.dump(rule_data, f)

            rules = self.engine.load_rules_from_directory(temp_dir)
            assert len(rules) == 2

    # Process email tests

    def test_process_email_matching_rule(self):
        """Test processing email with matching rule."""
        email = self.create_test_email(subject="Newsletter")
        rule = Rule(
            name="Test",
            predicate=RulePredicate.ANY,
            conditions=[
                Condition(FieldName.SUBJECT, StringPredicate.CONTAINS, "newsletter")
            ],
            actions=[Action(ActionType.MARK_AS_READ)]
        )
        result = self.engine.process_email(email, rule)
        assert ActionType.MARK_AS_READ in result["executed"]

    def test_process_email_non_matching_rule(self):
        """Test processing email with non-matching rule."""
        email = self.create_test_email(subject="Regular Email")
        rule = Rule(
            name="Test",
            predicate=RulePredicate.ANY,
            conditions=[
                Condition(FieldName.SUBJECT, StringPredicate.CONTAINS, "newsletter")
            ],
            actions=[Action(ActionType.MARK_AS_READ)]
        )
        result = self.engine.process_email(email, rule)
        assert result["executed"] == []

    def test_process_email_multiple_actions(self):
        """Test processing email with multiple actions."""
        email = self.create_test_email(subject="Newsletter")
        rule = Rule(
            name="Test",
            predicate=RulePredicate.ANY,
            conditions=[
                Condition(FieldName.SUBJECT, StringPredicate.CONTAINS, "newsletter")
            ],
            actions=[
                Action(ActionType.MARK_AS_READ),
                Action(ActionType.MOVE_TO_INBOX)
            ]
        )
        result = self.engine.process_email(email, rule)
        assert ActionType.MARK_AS_READ in result["executed"]
        assert ActionType.MOVE_TO_INBOX in result["executed"]

    def test_process_emails_batch(self):
        """Test processing multiple emails."""
        emails = [
            self.create_test_email(subject="Newsletter 1"),
            self.create_test_email(subject="Regular email"),
        ]
        emails[0].id = 1
        emails[1].id = 2

        rule = Rule(
            name="Newsletter",
            predicate=RulePredicate.ANY,
            conditions=[
                Condition(FieldName.SUBJECT, StringPredicate.CONTAINS, "newsletter")
            ],
            actions=[Action(ActionType.MARK_AS_READ)]
        )
        results = self.engine.process_emails(emails, rule)
        assert 1 in results
        assert 2 in results
        assert ActionType.MARK_AS_READ in results[1]["executed"]
        assert results[2]["executed"] == []

    def test_process_emails_with_multiple_rules(self):
        """Test processing emails with multiple rules."""
        emails = [
            self.create_test_email(subject="Newsletter from Company"),
        ]
        emails[0].id = 1

        rules = [
            Rule(
                name="Newsletter Rule",
                predicate=RulePredicate.ANY,
                conditions=[
                    Condition(FieldName.SUBJECT, StringPredicate.CONTAINS, "newsletter")
                ],
                actions=[Action(ActionType.MARK_AS_READ)]
            ),
            Rule(
                name="Company Rule",
                predicate=RulePredicate.ANY,
                conditions=[
                    Condition(FieldName.SUBJECT, StringPredicate.CONTAINS, "company")
                ],
                actions=[Action(ActionType.MOVE_TO_INBOX)]
            ),
        ]
        results = self.engine.process_emails_with_rules(emails, rules)
        # Both rules match, so both actions should be executed
        assert ActionType.MARK_AS_READ in results[1]["executed"]
        assert ActionType.MOVE_TO_INBOX in results[1]["executed"]

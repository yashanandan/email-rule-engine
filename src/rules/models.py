"""Rule models for email processing."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class FieldName(str, Enum):
    """Field names that can be used in conditions."""

    FROM = "from"
    SUBJECT = "subject"
    MESSAGE = "message"
    RECEIVED_DATE = "received_date"


class StringPredicate(str, Enum):
    """Predicates for string type fields."""

    CONTAINS = "contains"
    DOES_NOT_CONTAIN = "does_not_contain"
    EQUALS = "equals"
    DOES_NOT_EQUAL = "does_not_equal"


class DatePredicate(str, Enum):
    """Predicates for date type fields."""

    LESS_THAN_DAYS = "less_than_days"
    GREATER_THAN_DAYS = "greater_than_days"
    LESS_THAN_MONTHS = "less_than_months"
    GREATER_THAN_MONTHS = "greater_than_months"


class ActionType(str, Enum):
    """Types of actions that can be performed on emails."""

    MARK_AS_READ = "mark_as_read"
    MARK_AS_UNREAD = "mark_as_unread"
    MOVE_TO_INBOX = "move_to_inbox"
    MOVE_TO_BIN = "move_to_bin"


class RulePredicate(str, Enum):
    """Predicates for how conditions are evaluated in a rule."""

    ALL = "all"  # All conditions must match
    ANY = "any"  # At least one condition must match


@dataclass
class Condition:
    """Represents a single condition in a rule."""

    field: FieldName
    predicate: StringPredicate | DatePredicate
    value: str | int

    def to_dict(self) -> dict[str, Any]:
        """Convert condition to dictionary."""
        return {
            "field": self.field.value,
            "predicate": self.predicate.value,
            "value": self.value,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Condition":
        """Create condition from dictionary."""
        field = FieldName(data["field"])

        # Determine predicate type based on field
        if field == FieldName.RECEIVED_DATE:
            predicate = DatePredicate(data["predicate"])
        else:
            predicate = StringPredicate(data["predicate"])

        return cls(field=field, predicate=predicate, value=data["value"])


@dataclass
class Action:
    """Represents an action to be performed on emails."""

    action_type: ActionType

    def to_dict(self) -> dict[str, Any]:
        """Convert action to dictionary."""
        return {"action_type": self.action_type.value}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Action":
        """Create action from dictionary."""
        return cls(action_type=ActionType(data["action_type"]))


@dataclass
class Rule:
    """
    Represents a rule with conditions and actions.
    
    A rule has:
    - A name for identification
    - A predicate (ALL or ANY) that determines how conditions are evaluated
    - A list of conditions to check against emails
    - A list of actions to execute when conditions match
    
    If predicate is ALL: all conditions must match for actions to execute
    If predicate is ANY: at least one condition must match for actions to execute
    """

    name: str
    predicate: RulePredicate
    conditions: list[Condition]
    actions: list[Action]

    def to_dict(self) -> dict[str, Any]:
        """Convert rule to dictionary."""
        return {
            "name": self.name,
            "predicate": self.predicate.value,
            "conditions": [c.to_dict() for c in self.conditions],
            "actions": [a.to_dict() for a in self.actions],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Rule":
        """Create rule from dictionary."""
        return cls(
            name=data["name"],
            predicate=RulePredicate(data["predicate"]),
            conditions=[Condition.from_dict(c) for c in data["conditions"]],
            actions=[Action.from_dict(a) for a in data["actions"]],
        )

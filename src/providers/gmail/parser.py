"""Gmail email parsing utilities."""

import base64
import logging
from datetime import datetime, timezone
from typing import Any

from ..base import EmailData

logger = logging.getLogger(__name__)


def parse_gmail_message(message: dict[str, Any]) -> EmailData:
    """
    Parse a Gmail API message into EmailData.

    Args:
        message: Raw message from Gmail API.

    Returns:
        Parsed EmailData object.
    """
    # Extract message ID
    message_id = message.get("id", "")
    
    # Extract labels
    label_ids = message.get("labelIds", [])
    
    # Determine read status (UNREAD label means unread)
    is_read = "UNREAD" not in label_ids
    
    # Determine folder based on labels
    folder = _determine_folder(label_ids)
    
    # Parse headers
    headers = _parse_headers(message.get("payload", {}).get("headers", []))
    
    # Extract sender
    sender = headers.get("From", "")
    
    # Extract recipient
    recipient = headers.get("To", "")
    
    # Extract subject
    subject = headers.get("Subject", "")
    
    # Extract snippet
    snippet = message.get("snippet", "")
    
    # Parse received date from internalDate (milliseconds since epoch)
    internal_date = message.get("internalDate", "0")
    received_date = datetime.fromtimestamp(
        int(internal_date) / 1000, tz=timezone.utc
    )
    
    # Extract body
    body = _extract_body(message.get("payload", {}))
    
    return EmailData(
        message_id=message_id,
        sender=sender,
        recipient=recipient,
        subject=subject,
        body=body,
        snippet=snippet,
        received_date=received_date,
        is_read=is_read,
        labels=label_ids,
        folder=folder,
        raw_data=message,
    )


def _parse_headers(headers: list[dict[str, str]]) -> dict[str, str]:
    """
    Parse email headers into a dictionary.

    Args:
        headers: List of header dictionaries from Gmail API.

    Returns:
        Dictionary of header name to value.
    """
    result = {}
    for header in headers:
        name = header.get("name", "")
        value = header.get("value", "")
        result[name] = value
    return result


def _determine_folder(label_ids: list[str]) -> str:
    """
    Determine the primary folder based on Gmail labels.

    Args:
        label_ids: List of label IDs.

    Returns:
        Folder name string.
    """
    # Priority order for folder determination
    if "TRASH" in label_ids:
        return "TRASH"
    if "SPAM" in label_ids:
        return "SPAM"
    if "SENT" in label_ids:
        return "SENT"
    if "DRAFT" in label_ids:
        return "DRAFT"
    if "INBOX" in label_ids:
        return "INBOX"
    return "ALL"


def _extract_body(payload: dict[str, Any]) -> str:
    """
    Extract email body from Gmail payload.

    Handles both simple messages and multipart messages.

    Args:
        payload: Message payload from Gmail API.

    Returns:
        Extracted body text.
    """
    body = ""
    
    # Check if this is a simple message with body data
    body_data = payload.get("body", {}).get("data")
    if body_data:
        try:
            body = base64.urlsafe_b64decode(body_data).decode("utf-8")
            return body
        except Exception as e:
            logger.debug(f"Error decoding body: {e}")
    
    # Handle multipart messages
    parts = payload.get("parts", [])
    for part in parts:
        mime_type = part.get("mimeType", "")
        
        # Prefer plain text
        if mime_type == "text/plain":
            part_body = part.get("body", {}).get("data")
            if part_body:
                try:
                    body = base64.urlsafe_b64decode(part_body).decode("utf-8")
                    return body
                except Exception as e:
                    logger.debug(f"Error decoding part body: {e}")
        
        # Recursively handle nested parts
        if part.get("parts"):
            nested_body = _extract_body(part)
            if nested_body:
                return nested_body
    
    # Fall back to HTML if no plain text found
    for part in parts:
        mime_type = part.get("mimeType", "")
        if mime_type == "text/html":
            part_body = part.get("body", {}).get("data")
            if part_body:
                try:
                    body = base64.urlsafe_b64decode(part_body).decode("utf-8")
                    return body
                except Exception as e:
                    logger.debug(f"Error decoding HTML body: {e}")
    
    return body


def parse_gmail_messages(messages: list[dict[str, Any]]) -> list[EmailData]:
    """
    Parse multiple Gmail messages.

    Args:
        messages: List of raw messages from Gmail API.

    Returns:
        List of parsed EmailData objects.
    """
    results = []
    for message in messages:
        try:
            email_data = parse_gmail_message(message)
            results.append(email_data)
        except Exception as e:
            logger.error(f"Error parsing message {message.get('id', 'unknown')}: {e}")
    return results

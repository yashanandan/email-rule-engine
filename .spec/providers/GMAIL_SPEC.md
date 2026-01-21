# Gmail Provider Specification

## Overview

This document specifies the implementation details for the Gmail email provider integration using the official Gmail API.

## API Information

- **API**: Gmail API v1
- **SDK**: `google-api-python-client`, `google-auth-httplib2`, `google-auth-oauthlib`
- **Documentation**: https://developers.google.com/gmail/api
- **Authentication**: OAuth 2.0

## Prerequisites

### 1. Google Cloud Project Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select an existing one
3. Enable the Gmail API:
   - Navigate to "APIs & Services" > "Library"
   - Search for "Gmail API"
   - Click "Enable"

### 2. OAuth 2.0 Credentials

1. Go to "APIs & Services" > "Credentials"
2. Click "Create Credentials" > "OAuth client ID"
3. Select "Desktop app" as the application type
4. Download the credentials JSON file
5. Save it as `credentials/gmail_credentials.json`

### 3. OAuth Consent Screen

1. Configure the OAuth consent screen
2. Add the following scopes:
   - `https://www.googleapis.com/auth/gmail.readonly` (for fetching emails)
   - `https://www.googleapis.com/auth/gmail.modify` (for marking read/unread, moving)
3. Add test users (for development)

## Required Dependencies

```txt
google-api-python-client>=2.159.0
google-auth-httplib2>=0.2.0
google-auth-oauthlib>=1.2.1
```

## Environment Variables

```env
GMAIL_CLIENT_ID=your_client_id
GMAIL_CLIENT_SECRET=your_client_secret
GMAIL_TOKEN_PATH=.tokens/gmail_token.json
GMAIL_CREDENTIALS_PATH=credentials/gmail_credentials.json
```

## Implementation Details

### Class: `GmailProvider`

Location: `src/providers/gmail/provider.py`

#### Authentication Flow

```python
def authenticate(self) -> bool:
    """
    OAuth 2.0 authentication flow:
    1. Check for existing token in GMAIL_TOKEN_PATH
    2. If token exists and is valid, use it
    3. If token is expired, refresh it
    4. If no token, initiate OAuth flow (opens browser)
    5. Save token for future use
    """
```

#### API Endpoints Used

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `users.messages.list` | List messages in inbox |
| GET | `users.messages.get` | Get full message details |
| POST | `users.messages.modify` | Mark read/unread, add/remove labels |
| POST | `users.messages.trash` | Move to trash |
| POST | `users.messages.untrash` | Move out of trash |

### Label Mapping

| Action | Gmail Labels |
|--------|--------------|
| Mark as read | Remove `UNREAD` label |
| Mark as unread | Add `UNREAD` label |
| Move to inbox | Add `INBOX` label |
| Move to bin | Use `messages.trash` endpoint |

### Email Parsing

The Gmail API returns messages in a structured format. Key fields to extract:

- `id`: Message ID
- `threadId`: Thread ID
- `labelIds`: List of label IDs
- `payload.headers`: List of headers (From, To, Subject, Date)
- `payload.body.data`: Base64-encoded body (for simple messages)
- `payload.parts`: Message parts (for multipart messages)
- `snippet`: Short snippet of the message
- `internalDate`: Received timestamp (milliseconds since epoch)

### Error Handling

| Error Code | Description | Action |
|------------|-------------|--------|
| 401 | Invalid credentials | Re-authenticate |
| 403 | Insufficient permissions | Check scopes |
| 404 | Message not found | Log and skip |
| 429 | Rate limit exceeded | Implement backoff |
| 500 | Server error | Retry with backoff |

### Rate Limits

- Default quota: 250 quota units per second per user
- `messages.list`: 5 units per request
- `messages.get`: 5 units per request
- `messages.modify`: 5 units per request

Implement exponential backoff for rate limit handling.

## File Structure

```
src/providers/gmail/
├── __init__.py
├── provider.py      # Main GmailProvider class
├── auth.py          # OAuth authentication helpers
└── parser.py        # Email parsing utilities
```

## Testing Requirements

### Unit Tests

Location: `tests/providers/test_gmail.py`

1. Test authentication flow
2. Test email fetching and parsing
3. Test mark as read/unread
4. Test move to inbox/bin
5. Test error handling
6. Mock Gmail API responses

### Integration Tests

1. Test with real Gmail account (manual)
2. Test token refresh flow
3. Test rate limit handling

## Security Considerations

1. Never commit `credentials/gmail_credentials.json`
2. Never commit `.tokens/gmail_token.json`
3. Use environment variables for sensitive data
4. Implement token encryption at rest (optional)
5. Validate all API responses

## Usage Example

```python
from src.providers.gmail import GmailProvider

# Initialize provider
provider = GmailProvider()

# Authenticate
if provider.authenticate():
    # Fetch emails
    emails = provider.fetch_emails(max_results=50, folder="INBOX")
    
    # Mark as read
    provider.mark_as_read(emails[0].message_id)
    
    # Move to bin
    provider.move_to_bin(emails[1].message_id)
```

## Implementation Checklist

- [x] Create `src/providers/gmail/provider.py`
- [x] Implement `GmailProvider` class
- [x] Implement OAuth authentication
- [x] Implement `fetch_emails()` method
- [x] Implement `get_email()` method
- [x] Implement `mark_as_read()` method
- [x] Implement `mark_as_unread()` method
- [x] Implement `move_to_inbox()` method
- [x] Implement `move_to_bin()` method
- [x] Implement `revoke_authentication()` method
- [x] Add unit tests
- [x] Update README with Gmail setup instructions

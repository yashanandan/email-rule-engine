# Yahoo Provider Specification

## Overview

This document specifies the implementation details for the Yahoo Mail email provider integration using the Yahoo Mail API.

## API Information

- **API**: Yahoo Mail API
- **SDK**: `requests-oauthlib` (No official Python SDK)
- **Documentation**: https://developer.yahoo.com/mail/
- **Authentication**: OAuth 2.0

## Prerequisites

### 1. Yahoo Developer Account

1. Go to [Yahoo Developer Network](https://developer.yahoo.com/)
2. Sign in with your Yahoo account
3. Navigate to "My Apps"
4. Create a new app

### 2. App Configuration

1. Click "Create an App"
2. Configure:
   - Application Name: "Email Rule Processor"
   - Application Type: "Installed Application"
   - Redirect URI: `oob` (Out of Band) or `http://localhost:8080/callback`
   - API Permissions: Select "Mail" API with Read/Write access
3. Note the Client ID (Consumer Key) and Client Secret (Consumer Secret)

### 3. API Access Request

> **Important**: Yahoo Mail API access may require additional approval. You may need to:
> - Apply for elevated API access
> - Wait for approval (can take several days)
> - Use a Yahoo Business Mail account for certain features

## Required Dependencies

```txt
requests-oauthlib>=2.0.0
requests>=2.32.3
```

## Environment Variables

```env
YAHOO_CLIENT_ID=your_yahoo_client_id
YAHOO_CLIENT_SECRET=your_yahoo_client_secret
YAHOO_TOKEN_PATH=.tokens/yahoo_token.json
YAHOO_REDIRECT_URI=oob
```

## Implementation Details

### Class: `YahooProvider`

Location: `src/providers/yahoo/provider.py`

#### OAuth 2.0 Configuration

```python
YAHOO_AUTH_URL = "https://api.login.yahoo.com/oauth2/request_auth"
YAHOO_TOKEN_URL = "https://api.login.yahoo.com/oauth2/get_token"
YAHOO_API_BASE = "https://mail.yahooapis.com/ws/mail/v3.0"
```

#### Authentication Flow

```python
def authenticate(self) -> bool:
    """
    OAuth 2.0 authentication flow:
    1. Check for existing token in YAHOO_TOKEN_PATH
    2. If token exists and is valid, use it
    3. If token is expired, refresh using refresh_token
    4. If no token, initiate OAuth flow:
       a. Generate authorization URL
       b. Open browser for user authorization
       c. Receive authorization code
       d. Exchange code for access token
    5. Save tokens for future use
    """
```

#### API Endpoints Used

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/jsonrpc` | JSON-RPC endpoint for all operations |

Yahoo Mail API uses JSON-RPC 2.0 protocol for most operations:

```python
# Example request structure
{
    "method": "ListMessages",
    "params": {
        "fid": "Inbox",
        "numMid": 50,
        "startMid": 0
    }
}
```

### JSON-RPC Methods

| Method | Purpose |
|--------|---------|
| `ListMessages` | List messages in folder |
| `GetMessage` | Get full message details |
| `SetMessageRead` | Mark message as read/unread |
| `MoveMessages` | Move messages between folders |
| `DeleteMessages` | Delete messages (move to Trash) |

### Folder IDs

| Folder | FID |
|--------|-----|
| Inbox | `Inbox` |
| Trash | `Trash` |
| Sent | `Sent` |
| Draft | `Draft` |
| Bulk | `Bulk` (Spam) |

### Email Parsing

Yahoo Mail message structure:

```json
{
    "mid": "message_id",
    "from": {
        "email": "sender@example.com",
        "name": "Sender Name"
    },
    "to": [{
        "email": "recipient@example.com",
        "name": "Recipient Name"
    }],
    "subject": "Subject line",
    "receivedDate": 1234567890,
    "flags": {
        "isRead": false,
        "isFlagged": false
    },
    "snippet": "Message preview...",
    "part": [{
        "text": "Message body"
    }]
}
```

### Error Handling

| Error Code | Description | Action |
|------------|-------------|--------|
| 401 | Invalid/expired token | Refresh or re-authenticate |
| 403 | Forbidden | Check API permissions |
| 404 | Not found | Log and skip |
| 429 | Rate limited | Implement backoff |
| 500 | Server error | Retry with backoff |

### Rate Limits

Yahoo API rate limits vary based on:
- Account type (free vs. business)
- API approval level

Implement conservative rate limiting:
- 1 request per second minimum delay
- Exponential backoff on 429 errors

## File Structure

```
src/providers/yahoo/
├── __init__.py
├── provider.py      # Main YahooProvider class
├── auth.py          # OAuth authentication helpers
└── jsonrpc.py       # JSON-RPC client utilities
```

## Testing Requirements

### Unit Tests

Location: `tests/providers/test_yahoo.py`

1. Test authentication flow
2. Test email fetching and parsing
3. Test mark as read/unread
4. Test move operations
5. Test error handling
6. Mock Yahoo API responses

### Integration Tests

1. Test with real Yahoo account
2. Test token refresh flow
3. Test rate limit handling

## Security Considerations

1. Never commit OAuth tokens
2. Store tokens encrypted when possible
3. Use HTTPS for all API calls
4. Implement PKCE for added security
5. Validate all API responses

## Limitations

1. Yahoo Mail API has limited documentation
2. API access may require special approval
3. Rate limits are more restrictive than Gmail/Outlook
4. Some features may not be available for free accounts
5. JSON-RPC format requires custom handling

## Usage Example

```python
from src.providers.yahoo import YahooProvider

# Initialize provider
provider = YahooProvider()

# Authenticate
if provider.authenticate():
    # Fetch emails
    emails = provider.fetch_emails(max_results=50, folder="Inbox")
    
    # Mark as read
    provider.mark_as_read(emails[0].message_id)
    
    # Move to trash
    provider.move_to_bin(emails[1].message_id)
```

## Implementation Checklist

- [ ] Create `src/providers/yahoo/provider.py`
- [ ] Implement `YahooProvider` class
- [ ] Implement OAuth 2.0 authentication
- [ ] Implement token storage and refresh
- [ ] Implement `fetch_emails()` method
- [ ] Implement `get_email()` method
- [ ] Implement `mark_as_read()` method
- [ ] Implement `mark_as_unread()` method
- [ ] Implement `move_to_inbox()` method
- [ ] Implement `move_to_bin()` method
- [ ] Implement `revoke_authentication()` method
- [ ] Add JSON-RPC client utilities
- [ ] Add unit tests
- [ ] Update README with Yahoo setup instructions

## Notes

> **Warning**: Yahoo Mail API access can be challenging to obtain. Consider using Yahoo as a secondary provider option. Gmail and Outlook typically have better developer support and documentation.

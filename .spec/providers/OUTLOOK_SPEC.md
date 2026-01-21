# Outlook Provider Specification

## Overview

This document specifies the implementation details for the Microsoft Outlook email provider integration using the Microsoft Graph API.

## API Information

- **API**: Microsoft Graph API v1.0
- **SDK**: `msal`, `msgraph-sdk`
- **Documentation**: https://learn.microsoft.com/en-us/graph/api/resources/mail-api-overview
- **Authentication**: OAuth 2.0 with Azure AD

## Prerequisites

### 1. Azure AD App Registration

1. Go to [Azure Portal](https://portal.azure.com/)
2. Navigate to "Azure Active Directory" > "App registrations"
3. Click "New registration"
4. Configure:
   - Name: "Email Rule Processor"
   - Supported account types: "Accounts in any organizational directory and personal Microsoft accounts"
   - Redirect URI: `http://localhost:8000/callback` (for desktop app)
5. Note the Application (client) ID and Directory (tenant) ID

### 2. API Permissions

Add the following Microsoft Graph permissions (Delegated):

| Permission | Type | Description |
|------------|------|-------------|
| `Mail.Read` | Delegated | Read user mail |
| `Mail.ReadWrite` | Delegated | Read and write user mail |
| `User.Read` | Delegated | Sign in and read user profile |

### 3. Client Secret (Optional for Desktop Apps)

For desktop applications, you can use:
- Public client flow (no secret required)
- Or create a client secret in "Certificates & secrets"

## Required Dependencies

```txt
msal>=1.31.1
msgraph-sdk>=1.14.0
```

## Environment Variables

```env
OUTLOOK_CLIENT_ID=your_azure_app_client_id
OUTLOOK_CLIENT_SECRET=your_azure_app_client_secret  # Optional for public clients
OUTLOOK_TENANT_ID=common  # Use 'common' for multi-tenant
OUTLOOK_TOKEN_PATH=.tokens/outlook_token.json
```

## Implementation Details

### Class: `OutlookProvider`

Location: `src/providers/outlook/provider.py`

#### Authentication Flow

```python
def authenticate(self) -> bool:
    """
    OAuth 2.0 authentication using MSAL:
    1. Check for cached token
    2. If token exists, attempt silent acquisition
    3. If silent fails, initiate interactive flow
    4. Cache token for future use
    """
```

#### MSAL Configuration

```python
app = msal.PublicClientApplication(
    client_id=OUTLOOK_CLIENT_ID,
    authority=f"https://login.microsoftonline.com/{OUTLOOK_TENANT_ID}",
    token_cache=token_cache
)
```

#### API Endpoints Used

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/me/messages` | List messages |
| GET | `/me/messages/{id}` | Get message details |
| PATCH | `/me/messages/{id}` | Update message (read/unread) |
| POST | `/me/messages/{id}/move` | Move message to folder |

### Folder IDs

| Folder | Well-Known Name |
|--------|-----------------|
| Inbox | `inbox` |
| Deleted Items | `deleteditems` |
| Drafts | `drafts` |
| Sent Items | `sentitems` |
| Junk Email | `junkemail` |

### Email Parsing

Microsoft Graph message structure:

- `id`: Message ID
- `from.emailAddress.address`: Sender email
- `toRecipients[0].emailAddress.address`: Recipient email
- `subject`: Subject line
- `body.content`: Message body (HTML or text)
- `bodyPreview`: Snippet
- `receivedDateTime`: ISO 8601 timestamp
- `isRead`: Read status
- `parentFolderId`: Current folder

### Error Handling

| Error Code | Description | Action |
|------------|-------------|--------|
| 401 | Unauthorized | Re-authenticate |
| 403 | Access denied | Check permissions |
| 404 | Resource not found | Log and skip |
| 429 | Throttled | Retry with Retry-After header |
| 503 | Service unavailable | Retry with backoff |

### Rate Limits

Microsoft Graph implements throttling per user and per app:
- Check `Retry-After` header when receiving 429
- Implement exponential backoff
- Consider batching requests with `$batch` endpoint

## File Structure

```
src/providers/outlook/
├── __init__.py
├── provider.py      # Main OutlookProvider class
├── auth.py          # MSAL authentication helpers
└── graph_client.py  # Microsoft Graph client wrapper
```

## Testing Requirements

### Unit Tests

Location: `tests/providers/test_outlook.py`

1. Test authentication flow
2. Test email fetching and parsing
3. Test mark as read/unread
4. Test move to folder
5. Test error handling
6. Mock Graph API responses

### Integration Tests

1. Test with real Outlook/Microsoft 365 account
2. Test token refresh flow
3. Test throttling handling

## Security Considerations

1. Use MSAL's secure token cache
2. Never log tokens or sensitive data
3. Use HTTPS for all API calls (enforced by SDK)
4. Consider using Azure Key Vault for secrets
5. Validate all API responses

## Usage Example

```python
from src.providers.outlook import OutlookProvider

# Initialize provider
provider = OutlookProvider()

# Authenticate
if provider.authenticate():
    # Fetch emails
    emails = provider.fetch_emails(max_results=50, folder="inbox")
    
    # Mark as read
    provider.mark_as_read(emails[0].message_id)
    
    # Move to deleted items
    provider.move_to_bin(emails[1].message_id)
```

## Implementation Checklist

- [ ] Create `src/providers/outlook/provider.py`
- [ ] Implement `OutlookProvider` class
- [ ] Implement MSAL authentication
- [ ] Implement token caching
- [ ] Implement `fetch_emails()` method
- [ ] Implement `get_email()` method
- [ ] Implement `mark_as_read()` method
- [ ] Implement `mark_as_unread()` method
- [ ] Implement `move_to_inbox()` method
- [ ] Implement `move_to_bin()` method
- [ ] Implement `revoke_authentication()` method
- [ ] Add unit tests
- [ ] Update README with Outlook setup instructions

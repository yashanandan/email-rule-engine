# Gmail Provider

This module provides Gmail integration using the official Gmail API with OAuth 2.0 authentication.

## Prerequisites

### 1. Google Cloud Project Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select an existing one
3. Enable the Gmail API:
   - Navigate to **APIs & Services** > **Library**
   - Search for "Gmail API"
   - Click **Enable**

### 2. Create OAuth 2.0 Credentials

1. Go to **APIs & Services** > **Credentials**
2. Click **Create Credentials** > **OAuth client ID**
3. If prompted, configure the OAuth consent screen first
4. Select **Desktop app** as the application type
5. Name it (e.g., "Email Rule Processor")
6. Click **Create**
7. Download the JSON file

### 3. Configure OAuth Consent Screen

1. Go to **APIs & Services** > **OAuth consent screen**
2. Select **External** user type (or Internal for Workspace)
3. Fill in the app information
4. Add the following scopes:
   - `https://www.googleapis.com/auth/gmail.readonly`
   - `https://www.googleapis.com/auth/gmail.modify`
5. Add your email as a test user (required for External apps in testing)

### 4. Save Credentials

```bash
# Create credentials directory
mkdir -p credentials

# Save the downloaded JSON file as:
# credentials/gmail_credentials.json
```

## Configuration

### Environment Variables

Add to your `.env` file:

```env
# Gmail Provider Configuration
GMAIL_CREDENTIALS_PATH=credentials/gmail_credentials.json
GMAIL_TOKEN_PATH=.tokens/gmail_token.json
```

### Directory Structure

```
project/
├── credentials/
│   └── gmail_credentials.json    # OAuth credentials (from Google Cloud)
├── .tokens/
│   └── gmail_token.json          # OAuth token (created automatically)
└── .env
```

## Usage

### First Run (Authentication)

On the first run, a browser window will open for OAuth consent:

```bash
python fetch_emails.py gmail
```

1. Select your Google account
2. Click "Continue" on the unverified app warning (for test users)
3. Grant the requested permissions
4. The browser will show "Authentication successful!"
5. Token is saved for future use

### Fetching Emails

```bash
# Fetch from inbox (default)
python fetch_emails.py gmail

# Fetch with limit
python fetch_emails.py gmail --max-results 50

# Fetch with search query
python fetch_emails.py gmail --query "is:unread"
python fetch_emails.py gmail --query "from:example@gmail.com"
python fetch_emails.py gmail --query "subject:invoice"
python fetch_emails.py gmail --query "after:2024/01/01"

# Fetch from specific folder/label
python fetch_emails.py gmail --folder INBOX
python fetch_emails.py gmail --folder SENT
python fetch_emails.py gmail --folder TRASH
```

### Processing with Rules

```bash
# Process with rules
python process_emails.py gmail --rules-dir rules/

# Dry run
python process_emails.py gmail --dry-run
```

### Programmatic Usage

```python
from src.providers.gmail import GmailProvider

# Initialize
provider = GmailProvider()

# Authenticate (opens browser on first run)
if provider.authenticate():
    # Fetch emails
    emails = provider.fetch_emails(max_results=50, folder="INBOX")
    
    for email in emails:
        print(f"From: {email.sender}")
        print(f"Subject: {email.subject}")
        print(f"Date: {email.received_date}")
        print("---")
    
    # Mark as read
    provider.mark_as_read(emails[0].message_id)
    
    # Mark as unread
    provider.mark_as_unread(emails[0].message_id)
    
    # Move to trash
    provider.move_to_bin(emails[0].message_id)
    
    # Move to inbox (and untrash if needed)
    provider.move_to_inbox(emails[0].message_id)
```

## Gmail Search Query Syntax

The `--query` option supports Gmail's search syntax:

| Query | Description |
|-------|-------------|
| `from:sender@example.com` | From specific sender |
| `to:recipient@example.com` | To specific recipient |
| `subject:keyword` | Subject contains keyword |
| `is:unread` | Unread emails |
| `is:read` | Read emails |
| `is:starred` | Starred emails |
| `has:attachment` | Has attachments |
| `after:2024/01/01` | After date |
| `before:2024/12/31` | Before date |
| `older_than:7d` | Older than 7 days |
| `newer_than:1m` | Newer than 1 month |
| `label:important` | Has label |
| `in:inbox` | In inbox |
| `in:trash` | In trash |

Combine queries with spaces: `from:example.com is:unread has:attachment`

## API Rate Limits

Gmail API has quota limits:

| Operation | Quota Units |
|-----------|-------------|
| messages.list | 5 units |
| messages.get | 5 units |
| messages.modify | 5 units |
| messages.trash | 5 units |

Default quota: 250 units per second per user.

The provider implements exponential backoff for rate limit errors (HTTP 429).

## Troubleshooting

### "Access blocked: This app's request is invalid"

- Ensure you've added the correct scopes to OAuth consent screen
- Verify your email is added as a test user

### "Token has been expired or revoked"

Delete the token file and re-authenticate:

```bash
rm .tokens/gmail_token.json
python fetch_emails.py gmail
```

### "Credentials file not found"

Ensure `credentials/gmail_credentials.json` exists and the path is correct in `.env`.

### "Insufficient permission"

The OAuth consent screen needs these scopes:
- `gmail.readonly` - for fetching emails
- `gmail.modify` - for marking read/unread and moving

### Rate Limit Errors

The provider automatically retries with exponential backoff. If you still hit limits:
- Reduce `--max-results`
- Add delays between operations
- Check your quota in Google Cloud Console

## Security Notes

1. **Never commit** `credentials/gmail_credentials.json`
2. **Never commit** `.tokens/gmail_token.json`
3. Both are in `.gitignore` by default
4. Revoke tokens if compromised: [Google Account Permissions](https://myaccount.google.com/permissions)

## Files

| File | Description |
|------|-------------|
| `provider.py` | Main GmailProvider class |
| `auth.py` | OAuth 2.0 authentication |
| `parser.py` | Email parsing utilities |
| `__init__.py` | Package exports |

## Tests

```bash
# Run Gmail provider tests
pytest tests/providers/test_gmail.py -v
```

## References

- [Gmail API Documentation](https://developers.google.com/gmail/api)
- [Gmail API Python Quickstart](https://developers.google.com/gmail/api/quickstart/python)
- [OAuth 2.0 for Desktop Apps](https://developers.google.com/identity/protocols/oauth2/native-app)
- [Gmail Search Operators](https://support.google.com/mail/answer/7190)

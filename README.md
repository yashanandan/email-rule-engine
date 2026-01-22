# Email Rule Processor

A standalone Python script that integrates with email provider APIs to perform rule-based operations on emails.

> ⚠️ **Disclaimer**: This project was developed using AI Coding Assistants with developer supervision. While care has been taken to review and validate the code, there may be instances where certain decisions or implementations were overlooked by the developer. Please review the code and use at your own discretion.

## Features

- **OAuth 2.0 Authentication**: Secure authentication with email providers
- **Email Fetching**: Fetch and store emails in a local SQLite database
- **Rule-Based Processing**: Define rules in JSON files to automatically process emails
- **Multiple Actions**: Mark as read/unread, move to inbox/bin
- **Extensible Architecture**: Easy to add new email providers

## Supported Providers

| Provider | Status | Documentation |
|----------|--------|---------------|
| Gmail | ✅ Implemented | [Gmail README](src/providers/gmail/README.md) |
| Outlook | 📋 Planned | [Outlook Spec](.spec/providers/OUTLOOK_SPEC.md) |
| Yahoo | 📋 Planned | [Yahoo Spec](.spec/providers/YAHOO_SPEC.md) |

## Requirements

- Python 3.12+
- SQLite3 (included with Python)

## Project Structure

```
email-rule-engine/
├── src/
│   ├── database/           # Database models and connection
│   ├── providers/          # Email provider implementations
│   │   ├── base.py         # Abstract base class
│   │   ├── gmail/          # Gmail provider
│   │   │   └── README.md   # Gmail-specific documentation
│   │   ├── outlook/        # Outlook provider (planned)
│   │   │   └── README.md   # Outlook-specific documentation
│   │   └── yahoo/          # Yahoo provider (planned)
│   │       └── README.md   # Yahoo-specific documentation
│   ├── rules/              # Rule engine
│   └── utils/              # Utility functions
├── tests/                  # Unit tests
├── rules/                  # JSON rule files
├── .spec/                  # Specifications
├── fetch_emails.py         # Script to fetch emails
├── process_emails.py       # Script to process rules
├── requirements.txt
└── README.md
```

## Quick Start

### 1. Clone and Setup

```bash
git clone git@github.com:yashanandan/email-rule-engine.git
cd email-rule-engine

# Create virtual environment
python3.12 -m venv venv
source venv/bin/activate  # On Windows: .\venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env with your provider credentials
```

### 3. Setup Email Provider

Follow the setup guide for your chosen provider:
- **Gmail**: [src/providers/gmail/README.md](src/providers/gmail/README.md)
- **Outlook**: Coming soon
- **Yahoo**: Coming soon

### 4. Fetch Emails

```bash
python fetch_emails.py <provider> [options]
```

### 5. Process Rules

```bash
python process_emails.py <provider> [options]
```

## Usage

### Fetching Emails

```bash
# Basic fetch
python fetch_emails.py gmail

# With options
python fetch_emails.py gmail --max-results 50 --folder INBOX

# With search query
python fetch_emails.py gmail --query "from:example@gmail.com"

# Custom database path
python fetch_emails.py gmail --db-path /path/to/emails.db

# Verbose output
python fetch_emails.py gmail -v
```

**Options:**
| Option | Description | Default |
|--------|-------------|---------|
| `provider` | Email provider (`gmail`, `outlook`, `yahoo`) | Required |
| `--max-results` | Maximum emails to fetch | 100 |
| `--query` | Search query to filter emails | None |
| `--folder` | Folder to fetch from | INBOX |
| `--db-path` | Path to SQLite database | emails.db |
| `-v, --verbose` | Enable verbose logging | False |

> **Note:** The `--max-results` parameter is capped by provider API limits (Gmail: 500 per page). To fetch more emails, pagination must be implemented.

### Processing Emails with Rules

```bash
# Process with all rules in rules/ directory
python process_emails.py gmail

# Process with specific rule file
python process_emails.py gmail --rules-file rules/my_rules.json

# Dry run (evaluate without executing)
python process_emails.py gmail --dry-run

# Verbose output
python process_emails.py gmail -v
```

**Options:**
| Option | Description | Default |
|--------|-------------|---------|
| `provider` | Email provider | Required |
| `--rules-dir` | Directory with JSON rule files | rules/ |
| `--rules-file` | Specific rule file to process | None |
| `--db-path` | Path to SQLite database | emails.db |
| `--dry-run` | Evaluate without executing | False |
| `-v, --verbose` | Enable verbose logging | False |

### How Actions Work

Actions are executed **directly on the email provider** (e.g., Gmail) via API, not on the local database.

```
┌──────────────┐    ┌─────────────┐    ┌──────────────┐
│  Local DB    │───>│ Rule Engine │───>│  Gmail API   │
│ (read only)  │    │ (evaluate)  │    │ (execute)    │
└──────────────┘    └─────────────┘    └──────────────┘
```

**After processing:**
- ✅ Gmail reflects the changes (email marked as read, moved to bin, etc.)
- ⚠️ Local database still has the old state

### Syncing Database After Processing

To update the local database with the latest state from Gmail, re-run the fetch command:

```bash
# Re-fetch to sync database with Gmail
python fetch_emails.py gmail --query "your-original-query"

# Or fetch all recent emails
python fetch_emails.py gmail
```

This updates `is_read`, `labels`, and `folder` for existing emails without creating duplicates.

### Recommended Workflow

```bash
# 1. Fetch emails
python fetch_emails.py gmail --query "from:example.com"

# 2. Dry run to verify matches
python process_emails.py gmail --rules-file rules/my_rule.json --dry-run -v

# 3. Execute actions
python process_emails.py gmail --rules-file rules/my_rule.json -v

# 4. Sync database (optional)
python fetch_emails.py gmail --query "from:example.com"
```

## Creating Rules

Rules are defined in JSON files. Each file contains ONE rule with multiple conditions and actions.

### Rule Structure

```json
{
    "name": "Mark newsletters as read",
    "predicate": "any",
    "conditions": [
        {
            "field": "subject",
            "predicate": "contains",
            "value": "newsletter"
        },
        {
            "field": "from",
            "predicate": "contains",
            "value": "newsletter@"
        }
    ],
    "actions": [
        {
            "action_type": "mark_as_read"
        }
    ]
}
```

### Rule Predicates

| Predicate | Description |
|-----------|-------------|
| `all` | ALL conditions must match for actions to execute |
| `any` | At least ONE condition must match for actions to execute |

### Condition Fields

| Field | Description |
|-------|-------------|
| `from` | Sender's email address |
| `subject` | Email subject line |
| `message` | Email body content |
| `received_date` | Date/time email was received |

### String Predicates

| Predicate | Description |
|-----------|-------------|
| `contains` | Field contains the value |
| `does_not_contain` | Field does not contain the value |
| `equals` | Field exactly equals the value |
| `does_not_equal` | Field does not equal the value |

### Date Predicates

| Predicate | Description |
|-----------|-------------|
| `less_than_days` | Email is less than N days old |
| `greater_than_days` | Email is more than N days old |
| `less_than_months` | Email is less than N months old |
| `greater_than_months` | Email is more than N months old |

### Available Actions

| Action | Description |
|--------|-------------|
| `mark_as_read` | Mark the email as read |
| `mark_as_unread` | Mark the email as unread |
| `move_to_inbox` | Move the email to inbox |
| `move_to_bin` | Move the email to trash/bin |

### Example Rules

**1. Match ANY condition with single action:**

```json
{
    "name": "Mark newsletters as read",
    "predicate": "any",
    "conditions": [
        { "field": "subject", "predicate": "contains", "value": "newsletter" },
        { "field": "from", "predicate": "contains", "value": "newsletter@" }
    ],
    "actions": [
        { "action_type": "mark_as_read" }
    ]
}
```

**2. Match ALL conditions with multiple actions:**

```json
{
    "name": "Handle interview emails from company",
    "predicate": "all",
    "conditions": [
        { "field": "from", "predicate": "contains", "value": "company.com" },
        { "field": "subject", "predicate": "contains", "value": "Interview" },
        { "field": "received_date", "predicate": "less_than_days", "value": 2 }
    ],
    "actions": [
        { "action_type": "move_to_inbox" },
        { "action_type": "mark_as_read" }
    ]
}
```

**3. Using date predicates:**

```json
{
    "name": "Archive old promotional emails",
    "predicate": "all",
    "conditions": [
        { "field": "subject", "predicate": "contains", "value": "promo" },
        { "field": "received_date", "predicate": "greater_than_months", "value": 3 }
    ],
    "actions": [
        { "action_type": "move_to_bin" }
    ]
}
```

> 💡 **Tip:** Create one JSON file per rule in the `rules/` directory. Rules are loaded and processed in **alphabetical order** by filename. To control execution sequence, prefix filenames with numbers:
> ```
> rules/
> ├── 01_urgent_emails.json      # Processed first
> ├── 02_newsletters.json        # Processed second
> └── 03_archive_old.json        # Processed last
> ```

See `rules/` directory for more example rule files.

## Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/test_rules.py -v

# Run provider-specific tests
pytest tests/providers/test_gmail.py -v
```

## Database Access

Emails are stored in a SQLite database (default: `emails.db`).

### Using Python

```python
from src.database import DatabaseConnection, Email

db = DatabaseConnection("emails.db")

with db.session_scope() as session:
    # Get all emails
    emails = session.query(Email).all()
    
    # Get unread emails
    unread = session.query(Email).filter_by(is_read=False).all()
    
    # Get emails from a specific sender
    from_sender = session.query(Email).filter(
        Email.sender.contains("example.com")
    ).all()
```

### Using SQLite CLI

```bash
# Open database in interactive mode
sqlite3 emails.db

# Enable pretty output
.headers on
.mode column

# List tables and schema
.tables
.schema emails

# Exit
.exit
```

### Useful SQL Queries

```bash
# Quick query (one-liner, no interactive mode)
sqlite3 -header -column emails.db "SELECT id, sender, subject FROM emails LIMIT 5;"
```

**Count emails:**
```sql
SELECT COUNT(*) as total FROM emails;
SELECT COUNT(*) as unread FROM emails WHERE is_read = 0;
SELECT provider, COUNT(*) as count FROM emails GROUP BY provider;
```

**Search by sender or subject:**
```sql
SELECT id, sender, subject, received_date 
FROM emails 
WHERE sender LIKE '%example.com%';

SELECT id, sender, subject 
FROM emails 
WHERE subject LIKE '%newsletter%';
```

**Filter by date:**
```sql
-- Emails from the last 7 days
SELECT id, sender, subject, received_date 
FROM emails 
WHERE received_date >= datetime('now', '-7 days');

-- Emails from a specific date range
SELECT id, sender, subject, received_date 
FROM emails 
WHERE received_date BETWEEN '2026-01-01' AND '2026-01-31';
```

**Check email status:**
```sql
-- Find all unread emails
SELECT id, sender, subject FROM emails WHERE is_read = 0;

-- Find emails by folder
SELECT id, sender, subject FROM emails WHERE folder = 'INBOX';
```

**Verify rule matches (example):**
```sql
-- Emails matching: from contains 'company' AND subject contains 'interview'
SELECT id, sender, subject, received_date 
FROM emails 
WHERE sender LIKE '%company%' 
  AND subject LIKE '%interview%';
```

### Database Schema

| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| message_id | VARCHAR(255) | Unique message ID from provider |
| provider | VARCHAR(50) | Email provider name |
| sender | VARCHAR(255) | Sender email address |
| recipient | VARCHAR(255) | Recipient email address |
| subject | VARCHAR(500) | Email subject |
| body | TEXT | Email body content |
| snippet | VARCHAR(500) | Short preview text |
| received_date | DATETIME | When email was received |
| is_read | BOOLEAN | Read status |
| labels | VARCHAR(1000) | Comma-separated labels |
| folder | VARCHAR(100) | Current folder |
| created_at | DATETIME | Record creation time |
| updated_at | DATETIME | Last update time |

## Logging

Logs are written to both **console** and **log files** with daily rotation.

### Log Files Location

```
logs/
├── fetch_emails.log           # Current day's fetch logs
├── fetch_emails.log.2026-01-20  # Previous day
├── process_emails.log         # Current day's process logs
└── process_emails.log.2026-01-20
```

### Log Retention

- Logs are rotated daily at midnight
- Last 30 days of logs are retained
- Older logs are automatically deleted

### Viewing Logs

```bash
# View latest fetch logs
tail -f logs/fetch_emails.log

# View latest process logs
tail -f logs/process_emails.log

# Search for errors
grep ERROR logs/*.log

# View logs from a specific date
cat logs/fetch_emails.log.2026-01-20
```

### Verbose Mode

Use `-v` flag for debug-level logging:

```bash
python fetch_emails.py gmail -v
python process_emails.py gmail --dry-run -v
```

## Security

### Pre-commit Hooks

This project uses [Talisman](https://github.com/thoughtworks/talisman) to prevent secrets from being committed.

```bash
# Install Talisman (macOS)
brew install talisman

# Install as pre-commit hook
talisman --install-hook pre-commit
```

### Environment Variables

Never commit sensitive information. Use the `.env` file for:
- API keys
- OAuth credentials
- Client secrets

### Token Storage

OAuth tokens are stored in `.tokens/` directory, which is gitignored.

## Known Limitations

| Limitation | Why this is a problem? | Why I chose not to leave it as is? |
|------------|------------------------|------------------------------------|
| **Pagination** | Currently only the first page of results is fetched for any query. | Provider-agnostic feature needed for all email providers and this equires additional API calls and state management for each provider, so went with a simpler approach of using query parameters to fetch specific emails|
| **No attachment support** | Emails are fetched but attachments are not downloaded or stored. Rules cannot filter by attachment name or type. | Would increase storage and different db approach |
| **Body may contain HTML** | If an email has no plain text version, the HTML body is stored. Rules matching on the "message" field might match HTML tags. | This would add aditional steps to parse and store the message, will also need to decide on what all HTML tags to match and store.|
| **Single account per session** | OAuth token is per account. Cannot process multiple Gmail accounts in a single run. | Simplifies authentication flow, Multi-account support would require token management per account. Also given that this is going to be a standalone script this should be enough. |
| **Actions don't sync to local DB** | After processing (mark read, move to bin), the local database is not automatically updated. Re-run `fetch_emails.py` to sync the latest state from Gmail. | Keeps the scripts simple and stateless. Database is a cache, Provider API is the source of truth. |

## Dependency Updates

This project uses Dependabot to keep dependencies up to date. See `.github/dependabot.yml`.

## Contributing

1. Create a feature branch
2. Make your changes
3. Run tests: `pytest`
4. Submit a pull request

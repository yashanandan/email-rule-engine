# Email Rule Processor

A standalone Python script that integrates with email provider APIs to perform rule-based operations on emails.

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
happyfox/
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
git clone <repository-url>
cd happyfox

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

See `rules/` directory for example rule files.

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
sqlite3 emails.db
.tables
.schema emails
SELECT id, sender, subject, received_date FROM emails LIMIT 10;
.exit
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

## Dependency Updates

This project uses Dependabot to keep dependencies up to date. See `.github/dependabot.yml`.

## Contributing

1. Create a feature branch
2. Make your changes
3. Run tests: `pytest`
4. Submit a pull request

## License

MIT License - see LICENSE file for details

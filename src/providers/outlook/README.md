# Outlook Provider

> **Status**: 📋 Not yet implemented

This module will provide Microsoft Outlook/Microsoft 365 integration using the Microsoft Graph API.

## Planned Features

- OAuth 2.0 authentication via MSAL
- Email fetching from Outlook/Microsoft 365
- Mark as read/unread
- Move to inbox/deleted items

## Prerequisites (Planned)

1. Azure AD App Registration
2. Microsoft Graph API permissions (Mail.Read, Mail.ReadWrite)
3. Client ID and Tenant ID

## Configuration (Planned)

```env
OUTLOOK_CLIENT_ID=your_azure_app_client_id
OUTLOOK_CLIENT_SECRET=your_azure_app_client_secret
OUTLOOK_TENANT_ID=your_azure_tenant_id
OUTLOOK_TOKEN_PATH=.tokens/outlook_token.json
```

## Implementation Specification

See [OUTLOOK_SPEC.md](../../../.spec/providers/OUTLOOK_SPEC.md) for full implementation details.

## Contributing

If you'd like to implement this provider, please:

1. Review the specification document
2. Create a feature branch
3. Implement following the `BaseEmailProvider` interface
4. Add unit tests
5. Submit a pull request

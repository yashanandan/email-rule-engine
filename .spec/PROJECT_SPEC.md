# Task

- Write a standalone Python script that integrates with an email provider's API or SDK like Gmail, Outlook, Yahho and performs some rule based operations on emails.

## Task Details

- Authenticate to API or SDK using OAuth and fetch a list of emails from the user's inbox.
- Come up with a database table representation and store these emails there.
- Write another script that can process the emails based on some rules and take some actions on them using the API or SDK.
- These rules are to be stored in a JSON file, each file should contain atlease one rule.
- Each rule has a set of conditions with an overall predicate and a set of actions.
- Requirements for Rules
  - Example Screenshot:![1768926953587](image/SPEC/1768926953587.png)
  - Each rule has 3 properties:
    - Field Name: From, Subject, Message, Received Date/Time
    - Predicate:
      - String type fields: Contains, Does not Contain, Equals, Does not equal
      - Date type field: Less than or Greater than for days or months.
    - Value
  - A collection of Rules has one of 2 predicates:
    - All - indicates that all the given conditions must match in order to run the actions.
    - Any - indicates that at least one of the conditions must match in order to run the actions
  - Actions
    - Mark as read
    - Mark as unread
    - Move Message
      - Move to Inbox
      - Move to Bin

### Task Considerations

- This project is meant to be a standalone Python script, not a web server project.
- Use any 3rd party libraries you need for the assignment.
- Use any email provider's official API or SDK, DO NOT USE IMAP.
- Use any relational database for this preferably SQLite3
- Write proper unit tests to cover all the basic functionality

## Project Details

- The project must run on Python 3.12
- Follow proper folder structure for base functionality and features, create a separate folder for each provider
- Ensure that the latest packages or libraries are used
- Prepare a detailed README.md file including details on:
  - Setting up venv
  - Installing dependencies
  - How to run the script
  - How to run the test file
  - How to get access to the database
  - How to get the API key for the email provider
- Ensure the project is extensible to more than one email provider
  - Create a <PROVIDER_SPEC>.md file for every provider before implementing, implement only after the user's confirmation
  - The spec file must be created under .spec/providers
  - Create the necessary tests files to check the project's base functionality for the provider
- Add a proper .env.example file to show the format for secrets, api keys and oauth token as needed by each provider.
- Add a proper .gitignore file
  - Ignore any library or dependency file
  - Ignore all `.` files
  - Do not ignore .gitignore, .talisman, .spec files and folders

## Security Considerations

- Do not hardocde any secrets like password, api keys, oauth tokens
- Use .env files to access any secret.
- Use git pre-commit hook tools like talisman to prevent any secret from being committed
- Create a dependabot file to ensure the libraries are up to date and alert when there is any vulnerability in a library

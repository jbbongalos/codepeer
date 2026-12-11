# CodePeer

Student-to-student skill gap and peer matching platform, built with Flet and SQLite.

## What it does

CodePeer evaluates a student's programming skills through coding assessments and
identifies their specific technical weaknesses. Using a skill-based matching
algorithm, it recommends peers whose expertise directly matches the student's
identified skill gaps. It also tracks match requests through an approval workflow
(Requested -> Accepted -> Declined -> Completed) with separation of duties and
undo support, plus real-time progress tracking.

## Requirements

- Python 3.12 or newer
- Flet 0.86.5

## Setup

1. Create and activate a virtual environment.
2. Install dependencies: `pip install -r requirements.txt`
3. Run: `flet run` (or `python src/main.py`)

## Tests

Run the test suite:

```
pytest
```

Coverage:

```
pytest --cov=src --cov-report=term-missing
```

Lint:

```
ruff check .
```

## Database

SQLite database is created on first run in the user data folder
(`FLET_APP_STORAGE_DATA` or the OS data folder), not beside the code.
Schema is created automatically. Synthetic data only.

## Architecture

MVVM: Views (Flet code only) -> ViewModels (state and rules, no Flet imports)
-> Services (business rules, authorization) -> Repositories (SQL) -> SQLite.

## Integration option

State Option: match approval workflow with separation of duties (the requester
may not approve their own request) and undo support.

## Views

- Dashboard (home)
- Find Mentors (peer matching)
- My Mentorships (match workflow)
- Skill Assessments
- Summary (match counts by status)
- About (app name, version, team)

## Responsive layout

NavigationBar on narrow screens (< 600 px), NavigationRail on wide screens.

## Security and privacy

- Passwords hashed with bcrypt (salted).
- No secrets in source code.
- Synthetic data only.

## License

MIT License. See LICENSE.

## Credits

- Flet framework (https://flet.dev)
- bcrypt

## AI use disclosure

AI assistance was used for code scaffolding and documentation. Core security
code, IAS documents, and recordings were written by the team without AI, per
the IAS rules. See docs/contribution_and_ai_statement.md.

## Team

- Frontend
- Backend
- Tester

## Version

0.1.0

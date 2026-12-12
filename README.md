# CodePeer

Student-to-student skill gap and peer matching platform, built with Flet and SQLite.

## What it does

CodePeer evaluates a student's programming skills through coding assessments and
identifies their specific technical weaknesses. Using a skill-based matching
algorithm, it recommends peers whose expertise directly matches the student's
identified skill gaps. It also tracks match requests through an approval workflow
(Requested -> Accepted -> Completed, or Declined -> Requested to re-open) with
undo of the last status change, plus real-time progress tracking.

## How to use

1. **Sign up** (or sign in) with an email and password.
2. **Assessments** — record *your own* skill scores (0-100). Be honest: these
   drive your matches.
3. **Dashboard** — your lowest scores surface as skill gaps.
4. **Find Peers** — search a skill; peers scoring 80+ are suggested (max 3,
   ranked by score). **Request match** saves the request immediately.
5. **My Matches** — move each match with the status dropdown
   (Requested -> Accepted -> Completed, or Declined -> Requested to re-open).
   The card you just changed shows an **Undo** button that rolls that change
   back. Invalid jumps (e.g. Requested -> Completed) are rejected.
6. **Summary** — your match counts by status and completion rate.

Demo tip: to see a suggestion you need a *second* account that scored 80+ in
the skill you search for. Instead of registering accounts by hand, use the
seeded demo dataset: it is created automatically on first run (empty
database) and can be re-seeded or removed any time with `python seed_demo.py`
(`--reset` deletes demo data). All demo accounts use this password:
`CodePeer-Demo-2026!`. Running `python seed_demo.py` prompts for a password
and updates the demo accounts to use it:

| Email | Password | Notable scores |
|---|---|---|
| demo.alice@codepeer.dev | `CodePeer-Demo-2026!` | Python 45, JavaScript 38 (gaps); SQL 88, Git 92 |
| demo.bob@codepeer.dev | `CodePeer-Demo-2026!` | Python 95, JavaScript 90 |
| demo.carol@codepeer.dev | `CodePeer-Demo-2026!` | Python 85, SQL 93 |
| demo.dan@codepeer.dev | `CodePeer-Demo-2026!` | JavaScript 96, Git 88 |

Sign in as Alice, then Find Peers -> Python suggests Bob and Carol. Seeding
is idempotent and synthetic only. Assessments are always recorded for the
signed-in user.

## Requirements

- Python 3.12 or newer
- Flet 0.86.5

## Setup

1. Create and activate a virtual environment.
2. Install dependencies: `pip install -r requirements.txt`
3. Run from the project root: `flet run` (or `python main.py`)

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

MVVM: Views -> ViewModels (state and rules, no Flet imports)
-> Services (business rules, authorization) -> Repositories (SQL) -> SQLite.
Known debt: a few views still call repositories directly — tracked by
`check_layers.py` (non-blocking).

## Integration option

State Option: match approval workflow (Requested -> Accepted -> Completed,
Declined -> Requested to re-open) with undo of the last change in the UI.
The service layer enforces separation of duties (the requester may not
approve their own request).

## Views

- Dashboard (home: live counts, your skill gaps, how pairing works)
- Find Peers (skill search; requests are persisted)
- My Matches (match workflow: status dropdown, undo, details)
- Assessments (record and review *your own* scores)
- Skills (skill library, top scorers, add users/skills)
- Summary (match counts by status, pipeline share, completion rate)
- About (app name, version, team)

## Responsive layout

Custom ink sidebar on wide screens (>= 700 px); bottom NavigationBar on
narrow screens (< 700 px).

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

0.9.0

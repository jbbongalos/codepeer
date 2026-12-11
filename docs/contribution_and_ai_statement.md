# Contribution and AI Use Statement — CodePeer

## Team Contributions

| Member | Role | Contributions |
|--------|------|---------------|
| Frontend | Views, UI layout, responsive design | auth_view.py, home.py, matching.py, matches.py, assessments.py, about.py, summary.py, main.py |
| Backend | Data layer, services, viewmodels | repository.py, db.py, schema.sql, match_service.py, viewmodels/*.py, auth.py |
| Tester | Tests, documentation, test plan | tests/*.py, docs/test_plan.md, docs/srs.md, docs/architecture.md |

## AI Use Disclosure

AI assistance (Claude) was used for:
- Code scaffolding and boilerplate generation
- Debugging assistance (e.g., sign-in flow, database schema setup)
- Documentation drafting (README, SRS, architecture, test plan)
- Test case generation

Core security code (bcrypt hashing, parameterized SQL), IAS documents, and
manual testing were written by the team without AI, per the IAS rules.

## IAS Compliance

- Passwords hashed with bcrypt (salted) — no plaintext storage
- No secrets in source code
- Parameterized SQL (? placeholders) everywhere
- Deny-by-default for match approval (requester cannot approve own request)
- Logging to file in user data folder (no console in packaged app)
EOF
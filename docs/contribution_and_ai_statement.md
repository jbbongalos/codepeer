# Contribution and AI Use Statement — CodePeer

## Team Contributions

| Member | Role | Contributions |
|--------|------|---------------|
| Frontend | Views, UI layout, responsive design | auth_view.py, home.py, matching.py, matches.py, assessments.py, about.py, summary.py, main.py |
| Backend | Data layer, services, viewmodels | repository.py, db.py, schema.sql, match_service.py, viewmodels/*.py, auth.py |
| Tester | Tests, documentation, test plan | tests/*.py, docs/test_plan.md, docs/srs.md, docs/architecture.md |

## AI Use Disclosure

| Tool | Asked | Used | Changed / reviewed |
|---|---|---|---|
| Claude (earlier work; team to confirm) | Scaffolding, sign-in debugging, docs, and test ideas | Earlier project code and documentation | Team review is required; exact prompts and commit mapping should be completed by the team |
| OpenAI Codex (December 12, 2026) | Compare the current codebase with the combined project guide and implement missing requirements | Session/session revalidation, first-run demo-seed changes, permission-checked service operations, test expectation updates, and drafts of IAS documentation and README | Changes are in the current working tree; contributors must review, correct, and attribute them before submission |

AI was used to draft or modify core security code and IAS documents in this
work session. The earlier statement that all core security code and IAS
documents were written without AI is no longer accurate. The team must review
this work against course rules and complete the exact prompt/use/commit record
required by the instructor before submission.

## IAS Compliance

- Passwords hashed with bcrypt (salted) — no plaintext storage
- No secrets in source code
- Parameterized SQL (? placeholders) everywhere
- Deny-by-default for match approval (requester cannot approve own request)
- Logging to file in user data folder (no console in packaged app)

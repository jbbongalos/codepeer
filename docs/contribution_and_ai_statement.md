# Contribution and AI Use Statement — CodePeer

## Team Contributions

| Member | Role | Contributions |
|--------|------|---------------|
| Jake Laurence Pontanal | Frontend Developer | Auth UI and session integration, admin/audit screens, backup controls, dark mode, mobile navigation, and RBAC/security changes recorded in his commits. |
| Joshua Benedict Bongalos | Backend Developer | Authentication/session work, data and services, input validation, RBAC/security tests, administrator safeguards, and backup/restore evidence. |
| Kurt Hearick Mangente | Tester | Git history records integration of auth/session, demo-account, skills-dialog, UI feedback, summary, and match changes.|

## AI Use Disclosure

| Tool | How it was used | Work involved | Team review |
|---|---|---|---|
| Claude | The team reports using Claude for debugging suggestions, documentation help, and test ideas. | Exact files and extent of use are to be confirmed by the team. | The team will review affected work and complete any record required by the instructor. |
| OpenAI Codex | Used for requirement review, debugging guidance, and suggestions. Team members implemented and edited project code, with Codex assisting on selected backend changes and tests. | Authentication, authorization, validation, administrator safeguards, related tests, and IAS document drafts. | The team is responsible for reviewing, testing, and explaining the submitted work. |

AI assistance included guidance and suggestions, as well as drafting or editing selected backend code, tests, and IAS documents, including core security work. Team members are responsible for reviewing, testing, and explaining all submitted work. The team will complete any additional prompt/use record required by the instructor.

## IAS Compliance

- Passwords hashed with bcrypt (salted) — no plaintext storage
- No secrets in source code
- Parameterized SQL (? placeholders) everywhere
- Deny-by-default for match approval (requester cannot approve own request)
- Logging to file in user data folder (no console in packaged app)

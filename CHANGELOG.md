# Changelog

All notable changes to CodePeer are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/); versions
follow [Semantic Versioning](https://semver.org/).

## [1.0.0] - 2026-12-13

Combined final release for CCCS 106 + CS 319 (IAS Track B1).

### Added
- Role-based access control as data: 4 roles, 18 permissions in SQLite,
  checked fresh from the database on every protected operation.
- bcrypt authentication with 12-character/blocklist/72-byte password
  policy, lockout after 5 failed attempts, generic login errors, and
  expiring database-backed session tokens re-validated per request.
- Tamper-evident HMAC-chained audit log, including DENY entries for
  failed logins and permission refusals.
- Fernet field encryption for user email addresses; environment-first
  key loading with first-run key generation and fail-closed behavior.
- Permission-checked service layer (admin, auth, match workflow) with
  separation of duties: a learner cannot accept their own match request.
- Database backup/restore, user reports with moderation, and
  `scripts/seed_demo.py` for fictional demo data from source (no default
  demo password in source).
- Authorization-matrix test suite (`tests/test_authz_matrix.py`) and
  service-gate tests (`tests/test_admin_auth_services.py`).

### Changed
- All protected UI operations (match status/undo, add user/skill,
  assessments, match requests) now go through the service layer instead
  of calling repositories directly from views.
- First run of the packaged app creates the administrator through
  sign-up; demo accounts are no longer auto-seeded by the app.

### Fixed
- Removed fail-open `user_id = 1` fallbacks in views.
- Empty schema-only databases are treated as first run for key
  generation, while databases containing data still fail closed.

## [0.9.0] - 2026-12-12

- Beta release for peer testing: Flet/SQLite peer-matching application
  with assessments, skill-based peer suggestions, and the match approval
  workflow (Requested → Accepted/Declined → Completed, Declined →
  Requested) with undo.

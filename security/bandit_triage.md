# Bandit Finding Triage

Scanner: Bandit 1.9.4; scanned `src/` on 2026-12-13 (Python 3.13.2). Full output is in `security/bandit_report.txt`. Exit status 1 means findings were reported. There were no high-severity findings. Review each finding again after source changes.

| Rule / location | Severity | Triage and rationale | Disposition |
|---|---|---|---|
| B110 `src/data/db.py:97` | Low | Legacy email-index migration is explicitly best-effort; failure does not grant access or alter role checks. Catch is broad and silent, so future maintainers should consider logging the failure while preserving startup behavior. | Accepted low-risk finding; improvement recommended |
| B608 `src/data/demo_seed.py:317,323,326` | Medium | Placeholder count is derived from the in-memory list of demo user IDs; every value is still bound with `?`. The interpolated text contains only a generated sequence of placeholders, not user-provided values. | Reviewed false positive; retain query parameterization |
| B608 `src/data/repository.py:183` | Medium | SQL identifiers are selected from fixed internal field names in the function; field values are bound parameters. The identifier list is not copied from user input. | Reviewed false positive; keep the allow-listed field construction |
| B608 `src/data/repository.py:269,274` | Medium | `columns` is a fixed constant defined in the function; email/blind-index values are bound parameters. | Reviewed false positive |
| B110 `src/security/auth.py:195` | Low | If field-key loading/decryption fails after successful authentication, this display-only fallback uses the already available stored email value (legacy plaintext or redacted placeholder); it does not bypass authentication. | Accepted fail-soft display behavior; monitor logs/legacy data handling |
| B110 `src/utils/design_system.py:1133` | Low | Navigation fallback suppresses an exception from a best-effort UI routing helper; no authorization decision is made here. | Accepted UI resilience finding |

The summary reports 9 total issues because the three B608 source locations expand to six findings. The detailed scan output is authoritative. The SQL findings should be rechecked if query construction changes; never interpolate user-provided values into SQL text.

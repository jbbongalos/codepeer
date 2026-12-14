# Threat Model and Risk Register

## Scope and method

Scope: the local-first Flet app, its service layer, SQLite database, key file, backups, and local operator. STRIDE is used to identify threats. Scores are qualitative likelihood × impact on a 1–5 scale; residual ratings are planning estimates, not measured incident probabilities.

### Assets

Student email and display name (confidentiality), assessment scores and match history (confidentiality/integrity), account/password verifier/session (account security), administrator privileges (authorization), audit history (integrity), database/backups/keys (availability and confidentiality), and the application source/release (integrity).

### Data flow

User input → Flet view → ViewModel → service/authorization gate → repository → local SQLite; auth and audit routines also use the local key file. Backup operation copies protected database state to an encrypted backup and restore validates/decrypts a selected backup. There is no external sync/network trust boundary in the current architecture.

## STRIDE risks and traceability

| ID | STRIDE / threat | L | I | Control / mitigation | Verification |
|---|---|---:|---:|---|---|
| R01 | Spoofing: password guessing or credential stuffing | 3 | 4 | bcrypt, generic errors, failed-attempt lockout | `test_authz_matrix.py::test_authenticate_lockout_and_generic_errors`; `test_security_backend.py` auth tests |
| R02 | Spoofing: reuse of stolen session token | 2 | 4 | Expiration, token digest at rest, session revalidation and logout revocation | `test_admin_auth_services.py::test_session_token_stored_only_as_digest`, `::test_login_then_logout_revokes_session` |
| R03 | Tampering: SQL injection through email/search/skill fields | 2 | 4 | Bound SQL parameters; input validation | Repository/service tests; PT01 live payload check pending |
| R04 | Repudiation: user denies a privileged action | 2 | 3 | HMAC-chained audit events with actor/action/time | `test_authz_matrix.py::test_audit_chain_verifies_and_detects_tampering` |
| R05 | Information disclosure: DB theft exposes email | 3 | 4 | Fernet encryption and blind index | `test_authz_matrix.py::test_email_encryption_round_trip_and_masking`; `test_admin_auth_services.py::test_email_stored_blind_indexed_not_plaintext` |
| R06 | Information disclosure: password/session secret appears in logs or DB | 2 | 5 | bcrypt verifier; hashed token storage; avoid secret fields in audit details | `test_admin_auth_services.py::test_session_token_stored_only_as_digest`; review audit details |
| R07 | Elevation: student invokes admin operation directly | 3 | 5 | Server-side service permission gate, deny-by-default | `tests/test_authz_matrix.py`; admin service denial tests |
| R08 | Elevation: requester self-accepts match or unrelated user changes it | 2 | 4 | Ownership/separation-of-duties and state transition checks | `test_authz_matrix.py` match tests; `tests/test_match_service.py` |
| R09 | Tampering: attacker modifies/deletes audit row | 2 | 4 | HMAC chain verification | `test_authz_matrix.py::test_audit_chain_verifies_and_detects_tampering`; local-admin key replacement remains residual |
| R10 | Tampering/availability: malformed or hostile backup overwrites live DB | 2 | 5 | Validate and decrypt before replacement; reject invalid DB; backup evidence screenshots | `tests/test_service_input_validation.py::test_restore_backup_rejects_empty_database_without_overwriting_live_data`; `docs/evidence/backup-restore-invalid-rejected.png` |
| R11 | Elevation: role change/deactivation has stale authorization | 2 | 4 | Fresh DB permission lookup and session revalidation | `test_authz_matrix.py::test_role_change_takes_effect_immediately`, `::test_inactive_user_has_no_permissions` |
| R12 | Availability: loss/corruption of DB or key | 3 | 4 | Encrypted backup/restore; fail closed if keys missing over protected data | `test_authz_matrix.py::test_backup_and_restore_round_trip`; manual restore evidence |

## Residual risks and response

The device owner can modify program files, database, and local keys; local HMAC chaining cannot provide remote immutability. Lost keys may prevent decryption. The app has no centralized revocation or remote backup. Limit real personal data, restrict OS account access, keep an encrypted off-device copy of both database and key, and test restoration before relying on backups. A suspected account compromise should lead to local session revocation, password reset, preservation of a backup/log copy, and notification to the course project lead; follow institutional privacy/breach policy before handling real student data.

Peer-exchange penetration testing has not been performed. The individual PT items and actual results are tracked in `docs/test_and_pentest_report.md`; unexecuted items must remain marked pending.

# IAS RBAC Gate Check

**Status: implementation and automated checks present; instructor/peer demonstration still required.**

This checklist describes the current `main` branch schema and service-layer gates. It is not a substitute for the required live demonstration. The automated role × permission catalog test is `tests/test_authz_matrix.py::test_every_role_permission_pair_matches_schema`.

## Gate evidence

| Gate | Requirement | Implementation evidence | Automated evidence | Result |
|---|---|---|---|---|
| G1 | Password policy and salted adaptive hash | `src/security/auth.py`, `src/auth.py` | `tests/test_security_backend.py`; `tests/test_admin_auth_services.py` | Implemented; verify through demo |
| G2 | Generic login failure, throttling/lockout, inactive denial | `src/security/auth.py` | `test_authz_matrix.py::test_authenticate_lockout_and_generic_errors`; security backend auth tests | Implemented |
| G3 | Expiring session, logout revocation, deactivation takes effect | `src/security/auth.py`, `src/services/auth_service.py` | `test_admin_auth_services.py::test_session_token_stored_only_as_digest`; `::test_login_then_logout_revokes_session`; `::test_session_rejects_tampered_and_expired_tokens`; `test_authz_matrix.py::test_deactivated_user_cannot_log_in` | Implemented |
| G4 | Database-backed roles/permissions (≥4 roles, ≥12 permissions) | `src/data/schema.sql`; 4 roles and 18 permissions | `test_authz_matrix.py::test_rbac_catalog_has_at_least_4_roles_and_12_permissions` | Implemented |
| G5 | Central server-side checks and deny-by-default | `src/security/rbac.py`, `src/services/` | `test_authz_matrix.py`; `test_admin_auth_services.py` | Implemented for covered services; UI hiding alone is not relied on |
| G6 | Admin controls; protect last admin and prevent self-promotion | `src/services/admin_service.py` | `test_assign_role_and_set_active_gated_by_user_manage`; `test_last_active_admin_cannot_be_demoted_or_deactivated`; `test_admin_may_remove_an_admin_only_when_another_active_admin_remains` | Backend guard and regression coverage added; live demonstration still pending |
| G7 | Tamper-evident audit chain; no passwords/session tokens in event details | `src/security/audit.py`, `src/security/crypto.py` | `test_authz_matrix.py::test_audit_chain_verifies_and_detects_tampering`; auth/admin service tests | Implemented; key custody remains an operational risk |
| G8 | Every role × permission pair and negative cases tested | `tests/test_authz_matrix.py` | 4 × 18 catalog matrix plus scenario tests | Automated matrix present |

## Role × permission matrix

`✓` means granted in `src/data/schema.sql`; blank means denied by default.

| Permission | student | helper | admin | auditor |
|---|:---:|:---:|:---:|:---:|
| `assessment.create` | ✓ | ✓ | ✓ | |
| `assessment.view_own` | ✓ | ✓ | ✓ | |
| `assessment.view_all` | | | ✓ | ✓ |
| `skill.create` | | ✓ | ✓ | |
| `skill.view` | ✓ | ✓ | ✓ | ✓ |
| `peer.find` | ✓ | ✓ | ✓ | |
| `match.request` | ✓ | ✓ | ✓ | |
| `match.respond` | ✓ | ✓ | ✓ | |
| `match.complete` | ✓ | ✓ | ✓ | |
| `match.view_own` | ✓ | ✓ | ✓ | |
| `match.view_all` | | | ✓ | ✓ |
| `report.create` | ✓ | ✓ | ✓ | |
| `report.moderate` | | | ✓ | |
| `user.create` | | | ✓ | |
| `user.manage` | | | ✓ | |
| `audit.view` | | | | ✓ |
| `summary.view` | ✓ | ✓ | ✓ | ✓ |
| `security.backup` | | | ✓ | |

## Live demonstration checklist (not yet evidenced)

- [ ] Sign in once as each role and show permitted navigation/actions.
- [ ] Show denied service/API-equivalent operation for each role, including a student attempting user management and an auditor attempting a write.
- [ ] Change a user's role/deactivate the user, then show the change applies without restarting.
- [ ] Show last-active-admin protection and that regular registration cannot create an administrator.
- [ ] Show that a student cannot promote themself through the service layer.
- [ ] Trigger a denial and verify it is written to the audit log; tamper with a copy of the DB and show chain verification fails.
- [ ] Keep test accounts and screenshots synthetic; redact emails and never show passwords or key material.

## Notes

Permission names and assignments above are transcribed from the schema, not inferred from screen visibility. `admin` intentionally lacks `audit.view`; `auditor` is read-only. This is a local SQLite application, so the service layer is the authorization boundary inside the desktop process; it is not a remotely hosted server API.

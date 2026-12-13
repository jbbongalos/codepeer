# Business Impact Analysis and Recovery Plan

## Service and impact

The educational prototype supports login, recording skill scores, finding peers, and tracking peer requests. Loss of the local database interrupts the user's workflow and may lose assessment/match history. Exposure of the key may compromise encrypted fields/backups. The application is not a production service and has no SLA.

| Service/data | Impact if unavailable or lost | Recovery priority |
|---|---|---:|
| Authentication/account and role records | Users cannot access their local workspace; privilege state may be lost | 1 |
| Assessments, peer matches, reports | Learning/matching history lost | 2 |
| Audit history | Reduced ability to investigate changes | 2 |
| Skill library/preferences | Can be reconstructed or re-entered | 3 |

## Recovery objectives (proposed classroom targets)

These are team targets for the prototype, not measured guarantees. **RTO: 4 hours** to restore one user's workspace from a verified backup. **RPO: 24 hours** maximum acceptable data loss, assuming a daily backup. Team must approve or revise targets and test them against actual device/storage conditions.

## Backup and restore procedure

1. Use Admin → Backup & restore → Create backup; confirm the success message and record the generated path.
2. Preserve the matching `codepeer.key` separately in encrypted, access-limited storage. Without the key, encrypted backup content may not be recoverable.
3. Restore only a known-good backup path. The operation replaces the active DB; close other app instances first and ensure a current backup exists.
4. Reopen/sign in, verify account and representative assessment/match records, then verify the audit chain if available.
5. Record operator, start/end time, backup identifier, outcome, restored record checks, and any data loss.

## Evidence and current status

- Automated round trip: `tests/test_authz_matrix.py::test_backup_and_restore_round_trip`.
- Invalid backup rejection: `docs/evidence/backup-restore-invalid-rejected.png` and `tests/test_service_input_validation.py::test_restore_backup_rejects_empty_database_without_overwriting_live_data`.
- Valid restore UI evidence: `docs/evidence/backup-restore-valid.png` (database restored; sign-in required afterward).
- **Pending:** record measured recovery time, restore on a clean/unzipped install, verify the separate key backup/restore procedure, and have a second team member observe/sign off. Current evidence validates application-level restore, not disaster recovery of a lost device.

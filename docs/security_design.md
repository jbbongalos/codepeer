# Security Design

## System and trust boundaries

CodePeer is a local-first Flet desktop application. A user's local process contains the UI, ViewModels, service layer, repositories, and SQLite database. The OS user account and filesystem protect the data directory. There is no remote application server or Supabase synchronization in the accepted architecture (`docs/architecture.md`, ADR-002). Data does not leave the device as part of the described core workflow. This limitation must be stated in the project presentation.

Trust boundaries are: (1) user input into the application, (2) UI/ViewModel to service calls, (3) service authorization to repository/SQLite, and (4) local database/key files to the operating system. Treat the local device owner and anyone able to alter the application or key file as capable of bypassing client-side controls.

## Data classification

| Class | Examples | Handling |
|---|---|---|
| Public | Skill catalog, application version | May be displayed to signed-in users |
| Internal | Display name, skill scores, match state | Access through role/ownership gates; stored in local SQLite |
| Confidential | Email address, password verifier, session credential, encryption keys | Email encrypted and blind-indexed; password bcrypt hash; session token digest; keys outside DB; never log secret values |
| Security records | Audit actions, actor, target, integrity chain | HMAC chained; access limited to auditor/admin design policy; verify chain before relying on it |

## Controls and design decisions

- Passwords use bcrypt and the policy in `src/security/auth.py`; login errors are generic and failures trigger lockout.
- Sessions expire and are re-read against current database state; logout clears the server-side digest. The plaintext token is not stored in the DB.
- Roles and permissions are seeded database data. `require_permission` is called in protected service operations; ownership and match-transition rules are separate checks.
- SQLite statements use bound parameters. Scores and state values have service validation and schema constraints.
- Email content is Fernet-encrypted; a keyed blind index supports lookup. Database backups are encrypted and restore rejects invalid/unrecognized input.
- Audit events are HMAC chained. Audit failure is logged; because the app is local, a user with filesystem/key access could alter both the database and keys. The chain is tamper-evident, not remotely immutable.
- `codepeer.key` is stored beside the DB in the user data folder unless key environment variables are configured. Back up the key securely with the database; losing it can make protected data unavailable.

## Residual limitations

The current app is single-device/local-first, has no remote identity provider, no server-side central enforcement against a malicious device owner, and no demonstrated encrypted transport because it does not use a network service. UI accessibility, packaging integrity, OS account hardening, and secure key backup need operational validation. Do not claim Supabase real-time sync or cloud recovery unless implemented and tested separately.

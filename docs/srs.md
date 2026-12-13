# Software Requirements Specification (SRS) — CodePeer

**System name:** CodePeer — Student Skill-Gap and Peer-Matching Platform
**Version:** 1.0
**Date:** 2026-12-13
**Course:** CS 3110 — Software Engineering 1 (Capstone)

## 1. Introduction

### 1.1 Purpose
This SRS describes CodePeer, a local-first Flet desktop application that lets
students record programming skill scores and find student peers who have strong
scores in the same skill. Matching uses the latest local assessment data. This
build does not provide cloud or Supabase synchronization; the project uses the
combined-guide State Option workflow.

### 1.2 Scope
CodePeer manages users, skills, assessments, peer matches, and reports. It
provides peer matching based on skill scores, an approval workflow for match
requests, and a summary of progress.

### 1.3 Definitions
- **Learner**: a student seeking help in a skill.
- **Helper / Peer**: a student strong in a skill who can mentor.
- **Match**: a pairing of a learner and a helper for one skill.

## 2. Overall Description

### 2.1 Product perspective
Standalone Flet desktop application backed by SQLite in the OS user-data
folder. No external services required (State Option integration).

### 2.2 User classes
- Student (learner)
- Helper (student peer)
- Administrator
- Auditor (read-only security oversight)

### 2.3 Operating environment
Windows / macOS / Linux desktop; Python 3.12+ or packaged executable.

## 3. Functional Requirements

| ID | Requirement |
|----|-------------|
| FR-01 | The system shall allow a user to register with display name and email. |
| FR-02 | The system shall allow a user to log in with email and password. |
| FR-03 | The system shall hash passwords with bcrypt (salted). |
| FR-04 | The system shall allow a user to create a skill assessment (user, skill, score 0-100). |
| FR-05 | The system shall store assessments persistently in SQLite. |
| FR-06 | The system shall list all assessments of a user. |
| FR-07 | The system shall suggest up to 3 peers for a skill with score >= 80, active, not the learner, not blocked. |
| FR-08 | The system shall sort peer suggestions by score descending, then user id ascending. |
| FR-09 | The system shall identify the weakest skill of a user. |
| FR-10 | The system shall allow a learner to request a match with a helper for a skill. |
| FR-11 | The system shall prevent a user from requesting themselves as a peer. |
| FR-12 | The system shall allow a helper to accept or decline a match request. |
| FR-13 | The system shall prevent the requester from approving their own request (separation of duties). |
| FR-14 | The system shall allow marking an accepted match as completed. |
| FR-15 | The system shall allow declining a match to be re-opened (Declined -> Requested). |
| FR-16 | The system shall support undo of the last status change. |
| FR-17 | The system shall list matches involving a user. |
| FR-18 | The system shall allow reporting a user (creates an open report, blocking suggestions). |
| FR-19 | The system shall show a summary of match counts by status. |
| FR-20 | The system shall provide an About view showing app name, version, and team. |
| FR-21 | The system shall create regular sign-ups with the least-privileged student role; administrator creation is an explicit first-run operation. |
| FR-22 | The system shall enforce role permissions and record protected denials/actions in an integrity-checked audit log. |
| FR-23 | The system shall support account deactivation, reactivation, and role assignment only through authorized administration; it shall protect the last active administrator. |
| FR-24 | The system shall expire and revoke sessions and reject stale, tampered, or expired session credentials. |
| FR-25 | The system shall protect email fields and database backups at rest and reject invalid restore input without replacing live data. |
| FR-26 | The system shall validate user inputs, including email, password, role, match status, and 0–100 assessment scores, in service code. |

## 4. Use Cases

### UC-1: Take Skill Assessment
Actor: Student. Precondition: logged in. Main flow: student selects a skill,
enters a score 0-100, saves. Postcondition: assessment stored.

### UC-2: Find Peer Mentor
Actor: Student (learner). Precondition: has at least one assessment. Main flow:
system computes weakest skill, suggests up to 3 eligible peers. Postcondition:
learner sees peer list.

### UC-3: Request and Approve Match
Actor: Learner, Helper. Main flow: learner requests match; helper accepts or
declines; accepted match can be completed; declined can be re-opened. Undo
available. Postcondition: match status updated.

### UC-4: View Summary
Actor: Student. Main flow: system shows match counts by status and total.
Postcondition: summary displayed.

## 5. Non-Functional Requirements

- NFR-01 Performance: database interactions should not freeze the UI; performance target requires measurement on the target machine.
- NFR-02 Usability: target layouts are 360 px and 1280 px; mobile-width verification remains pending.
- NFR-03 Security: bcrypt password hashes, permissions enforced by services, encryption of confidential fields/backups, and no committed secrets.
- NFR-04 Reliability: invalid backup must not replace live data; valid restore and rejected restore are evidenced in `docs/evidence/`.
- NFR-05 Maintainability: layered MVVM, automated tests, and Ruff; `check_layers.py` currently reports no violations.
- NFR-06 Portability: source checkout runs on Python 3.12+; packaged standalone executable has not been verified in this evidence set.

## 6. Requirements Traceability Matrix (RTM)

| Req ID | Design element | Test |
|--------|----------------|------|
| FR-01–03 | Registration and login | `tests/test_auth_service.py`, `tests/test_security_backend.py`, `tests/test_admin_auth_services.py` |
| FR-04–06 | Assessment validation/persistence/reads | `tests/test_repository.py`, `tests/test_service_input_validation.py`, `tests/test_admin_auth_services.py` |
| FR-07–09 | Peer suggestion and weakest-skill ranking | `tests/test_matching.py`, `tests/test_viewmodels.py`, `tests/test_service_input_validation.py` |
| FR-10–17 | Match request, transitions, ownership, undo and reads | `tests/test_repository.py`, `tests/test_match_service.py`, `tests/test_authz_matrix.py`, `tests/test_viewmodels.py` |
| FR-18–20 | Reporting, summary, About | `tests/test_admin_auth_services.py`; manual UI evidence/UAT still required for rendered views |
| FR-21–24 | First admin, RBAC, administration, session | `tests/test_admin_auth_services.py`, `tests/test_authz_matrix.py`, `tests/test_security_backend.py` |
| FR-25 | Encryption, backup/restore | `tests/test_authz_matrix.py`, `tests/test_admin_auth_services.py`, `tests/test_service_input_validation.py`, `docs/evidence/` |
| FR-26 | Service-side validation | `tests/test_auth_service.py`, `tests/test_service_input_validation.py` |

## 7. Open verification items

- Three-participant UAT and role-based live demonstration.
- Python 3.12 local verification and latest GitHub Actions green run.
- Mobile-width screenshot/check and standalone packaged-executable check (packaging is tracked separately by the team).
- Bandit/pip-audit outputs and peer-run IAS penetration-test results.
- Final privacy notice/retention review by the instructor or institution.

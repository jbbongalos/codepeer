# Software Requirements Specification (SRS) — CodePeer

**System name:** CodePeer — Real-Time Skill Gap & Peer Matching Platform
**Version:** 1.0
**Date:** 2026-12-08
**Course:** CS 3110 — Software Engineering 1 (Capstone)

## 1. Introduction

### 1.1 Purpose
This SRS describes the functional and non-functional requirements of CodePeer,
a web-based platform that evaluates students' programming skills through coding
assessments and matches students whose skills are weak with peers who are strong
in the same skill.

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
Standalone Flet desktop application backed by SQLite. No external services
required (State Option integration).

### 2.2 User classes
- Student (learner/helper)
- Administrator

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

- NFR-01 Performance: UI must not freeze during DB operations.
- NFR-02 Usability: usable at 360 px and 1280 px widths.
- NFR-03 Security: passwords hashed with bcrypt; no secrets in code.
- NFR-04 Reliability: no traceback shown to user; errors logged to file.
- NFR-05 Maintainability: MVVM; ruff clean; >= 15 pytest tests.
- NFR-06 Portability: runs as standalone executable without Python.

## 6. Requirements Traceability Matrix (RTM)

| Req ID | Design element | Test |
|--------|----------------|------|
| FR-01 | users table, add_user | test_repository |
| FR-02 | auth_view, verify_password | test_auth |
| FR-03 | auth.py bcrypt | test_auth |
| FR-04 | save_assessment | test_repository |
| FR-05 | SQLite db.py | test_repository |
| FR-06 | list_assessments | test_repository |
| FR-07 | suggest_peers | test_matching |
| FR-08 | suggest_peers sort | test_matching |
| FR-09 | weakest_skill | test_matching |
| FR-10 | add_match | test_repository |
| FR-11 | create_request (self check) | test_match_service |
| FR-12 | change_status Accepted/Declined | test_match_service |
| FR-13 | separation of duties | test_match_service |
| FR-14 | change_status Completed | test_match_service |
| FR-15 | Declined -> Requested | test_match_service |
| FR-16 | undo | test_match_service |
| FR-17 | list_matches | test_repository |
| FR-18 | get_blocked_ids, reports | test_repository |
| FR-19 | summary_view | (manual) |
| FR-20 | about_view | test_smoke |

## 7. Deferred requirements

None at this time.

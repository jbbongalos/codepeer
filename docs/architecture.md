# Architectural Blueprint — CodePeer

## 1. Quality Attribute Scenarios

| ID | Quality attribute | Scenario | Measurable response | Tactic |
|----|-------------------|----------|---------------------|--------|
| QA-01 | Usability | User on a 360 px phone opens the app | All controls visible, no overlap, within 2 s | Responsive layout (custom sidebar vs bottom NavigationBar under 700 px) |
| QA-02 | Performance | User saves an assessment | UI does not freeze; feedback < 200 ms | Async-friendly handlers, indexed SQLite |
| QA-03 | Security | Attacker submits SQL in a field | Query parameterized, no data leak | ? placeholders, never f-strings |
| QA-04 | Reliability | DB file missing on first run | Schema created, app starts | create_schema on connect |
| QA-05 | Maintainability | New view added | Only views/ + main.py touched | MVVM layering |

## 2. Architectural Style Decision

**Chosen style: Layered (MVVM + Service layer).**

Weighted decision matrix (scale 1-5):

| Criterion (weight) | Layered/MVVM | MVC | Microservices |
|--------------------|--------------|-----|---------------|
| Testability (3) | 5 | 3 | 2 |
| Simplicity for team of 3 (3) | 5 | 4 | 1 |
| Separation of concerns (2) | 5 | 3 | 4 |
| Deployability (2) | 5 | 4 | 2 |
| **Weighted total** | **45** | **31** | **19** |

Layered/MVVM wins. Microservices rejected (overkill for a desktop app). MVC rejected (ViewModels keep state cleaner than controllers).

## 3. ADRs

### ADR-001: Use Flet 0.86.5
- **Status:** Accepted
- **Context:** Need cross-platform desktop app; team knows Python.
- **Decision:** Use Flet 0.86.5, pinned in pyproject.toml.
- **Consequences:** Single codebase for desktop; web build does not count alone (R12).

### ADR-002: SQLite in user data folder
- **Status:** Accepted
- **Context:** Need persistence without a server; data must survive restarts.
- **Decision:** SQLite file in FLET_APP_STORAGE_DATA / OS data folder; schema created on first run.
- **Consequences:** No Supabase dependency; simpler packaging.

### ADR-003: State Option (approval workflow) over REST API
- **Status:** Accepted
- **Context:** R6 requires API or advanced state management.
- **Decision:** Implement State Option: match approval workflow with separation of duties and undo.
- **Consequences:** No network dependency; doubles as IAS separation-of-duties control.

### ADR-004: bcrypt for password hashing
- **Status:** Accepted
- **Context:** IAS G1 requires salted adaptive hashes.
- **Decision:** bcrypt with auto-generated salt.
- **Consequences:** Slower login (acceptable), no plaintext storage.

## 4. C4 Diagrams

### 4.1 Context (Level 1)
```
[Student] --uses--> [CodePeer desktop app]
[Administrator] --manages--> [CodePeer desktop app]
[CodePeer desktop app] --reads/writes--> [SQLite DB (user data folder)]
```

### 4.2 Container (Level 2)
```
+---------------------------+
|   Flet UI (views/)        |  <- Flet code only
+-------------+-------------+
              |
+-------------v-------------+
| ViewModels (viewmodels/)  |  <- state, rules, no Flet imports
+-------------+-------------+
              |
+-------------v-------------+
| Services (services/)      |  <- business rules, authorization
+-------------+-------------+
              |
+-------------v-------------+
| Repositories (data/)      |  <- parameterized SQL
+-------------+-------------+
              |
+-------------v-------------+
| SQLite (user data folder) |
+---------------------------+
```

### 4.3 Layer diagram
Views -> ViewModels -> Services -> Repositories -> Database.
ViewModels never import Flet; repositories are the only SQL callers.

## 5. Design Pattern Cards

### Pattern 1: Repository
- **Intent:** Mediate between domain and data mapping layers.
- **Where:** src/data/repository.py
- **UML:** Repository interface -> SQLiteRepository

### Pattern 2: ViewModel (Observer-like)
- **Intent:** Hold view state and rules; views only draw state and forward actions.
- **Where:** src/viewmodels/
- **UML:** ViewModelBase <- AssessmentViewModel, MatchingViewModel, ...

### Pattern 3: Service Layer / Facade
- **Intent:** Centralize business rules and authorization (single gate).
- **Where:** src/services/match_service.py (MatchService)
- **UML:** MatchService aggregates MatchRecord; enforces transitions and separation of duties.

## 6. Component Interface Contracts

- `MatchService.change_status(match_id, new_status, actor_id)` raises
  `InvalidTransition` or `SeparationOfDutiesError`.
- `repository.update_match_status(conn, match_id, status)` returns bool.
- `ViewModels` never import Flet. `Views` should not run SQL directly
  (known exceptions are catalogued in §8 as technical debt).

## 7. Security-by-design controls

- Parameterized SQL (? placeholders) everywhere.
- Passwords hashed with bcrypt.
- No secrets in source.
- Deny-by-default for match approval (requester cannot approve own request).
- Logging to file in user data folder (no console in packaged app).

## 8. check_layers.py output

Run `python check_layers.py` (non-blocking; exits 0 either way).
Current result: **known violations (technical debt)** — four views import
`data.db` / `data.repository` directly instead of going through ViewModels:

- `src/views/auth_view.py` (sign-in queries, account creation)
- `src/views/matches.py` (match list, status updates, details)
- `src/views/skills.py` (add-user / add-skill dialogs)
- `src/views/summary.py` (match counts)

All other layer rules pass: ViewModels import no Flet; Services import no
views. Recommendation: move the remaining direct repository calls behind
ViewModels (as already done for matching requests, which now flow
View -> MatchingViewModel -> MatchService -> Repository).

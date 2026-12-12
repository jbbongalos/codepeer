# Test Plan — CodePeer

## 1. Scope
Unit and integration tests for ViewModels, repositories, auth, and the match
service. Manual system tests and UAT for the UI.

## 2. Entry criteria
- Code compiles (`python -c "import main"` from the project root).
- ruff check . reports no problems.
- Database schema creates on first run.

## 3. Exit criteria
- All pytest tests passing (69 at last full run).
- Coverage of ViewModel and repository modules reported.
- All manual system test cases executed with actual results recorded.
- UAT with >= 3 representative users completed.

## 4. Test design

### 4.1 Black-box
- Equivalence classes for score (0-100 valid, <0, >100, non-int).
- Boundary values: 0, 79, 80, 100.
- Invalid status transitions.

### 4.2 White-box
- Branch coverage of suggest_peers (each filter branch).
- change_status transition table.

## 5. Manual system test cases

| ID | Scenario | Steps | Expected | Actual |
|----|----------|-------|----------|--------|
| TC-01 | Register user | Enter name+email, submit | User created | |
| TC-02 | Login wrong password | Wrong password | Generic error, no traceback | |
| TC-03 | Create assessment score 95 | Save | Stored, listed | |
| TC-04 | Score out of range | Enter 150 | Friendly error near field | |
| TC-05 | Suggest peers | Assess 3 users, find peers | Up to 3 sorted by score | |
| TC-06 | Self not suggested | Learner has high score | Excluded | |
| TC-07 | Blocked user excluded | Report user, suggest | Excluded | |
| TC-08 | Request match | Learner clicks Request match on a peer | Persisted, status Requested (visible in My Matches) | |
| TC-09 | Requester cannot approve | Service layer: request_match/change_status as the requester | SeparationOfDutiesError (unit-tested in test_match_service.py) | |
| TC-10 | Helper accepts | Set status dropdown to Accepted | Status Accepted | |
| TC-11 | Complete match | Accepted -> set dropdown to Completed | Status Completed | |
| TC-12 | Reopen declined | Declined -> set dropdown to Requested | Status Requested | |
| TC-13 | Undo | Change status via dropdown, then click Undo on that card | Previous status restored in DB | |
| TC-14 | Summary view | Open summary | Counts by status | |
| TC-15 | Mobile layout | Width 360 px | Bottom NavigationBar, no overlap | |
| TC-16 | Desktop layout | Width 1280 px | Sidebar navigation, no overlap | |

## 6. UAT (>= 3 users)

| User | Task | Outcome | Comment |
|------|------|---------|---------|
| U1 | Register and take an assessment | | |
| U2 | Find a peer mentor | | |
| U3 | Request and complete a match | | |

## 7. Defect log summary

(To be filled during testing.)

## 8. Test summary report

- pytest result: 69 passed
- Coverage (ViewModels + repository): repository 90%, viewmodels 65%,
  match_workflow 100%, matching 100% (`pytest --cov=src.viewmodels
  --cov=src.data.repository --cov-report=term`)
- ruff: all checks passed

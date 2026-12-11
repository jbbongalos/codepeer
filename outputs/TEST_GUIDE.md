# CodePeer — Test & Run Guide

## 1. Prerequisites

- Python 3.12+ installed
- Dependencies installed: `pip install -r requirements.txt`

## 2. Run the App

```bash
cd C:\Path\to\project\folder\
python main.py
```

Or with Flet:
```bash
cd C:\Path\to\project\folder\
flet run src/main.py
```

A desktop window opens. On first run, a SQLite database is created in your user data folder.

## 3. Automated Tests

```bash
cd C:\Path\to\project\folder\
python -m pytest -v        # 56 tests, all should pass
python -m ruff check .     # All checks passed
```

## 4. Manual System Test Cases

Open the app and walk through each scenario. Record results in `docs/test_plan.md`.

### TC-01: Register user
- **Steps:** Open app → Sign Up → enter name, email, password (min 8 chars), confirm, accept terms → click Sign Up
- **Expected:** Account created, success message, redirected to Sign In

### TC-02: Login wrong password
- **Steps:** Enter valid email + wrong password → click Sign In
- **Expected:** "Invalid email or password." error, no traceback

### TC-03: Create assessment score 95
- **Steps:** Login → Skill Assessments → select skill, enter score 95 → Save
- **Expected:** Assessment stored and listed with score 95

### TC-04: Score out of range
- **Steps:** Enter score 150 → Save
- **Expected:** Friendly error (score must be 0-100)

### TC-05: Suggest peers
- **Steps:** Register 3 users, each assess same skill with scores 90, 85, 70 → login as learner → Find Mentors
- **Expected:** Up to 3 peers shown, sorted by score descending

### TC-06: Self not suggested
- **Steps:** Learner has score 90 in skill, search peers
- **Expected:** Learner excluded from results

### TC-07: Blocked user excluded
- **Steps:** Report user B, then suggest peers for B's skill
- **Expected:** User B not in results

### TC-08: Request match
- **Steps:** Learner clicks "Request Match" on a peer
- **Expected:** Match created, status = Requested

### TC-09: Requester cannot approve
- **Steps:** Requester clicks Accept on their own request
- **Expected:** SeparationOfDutiesError

### TC-10: Helper accepts
- **Steps:** Helper clicks Accept
- **Expected:** Status = Accepted

### TC-11: Complete match
- **Steps:** Accepted → click Complete
- **Expected:** Status = Completed

### TC-12: Reopen declined
- **Steps:** Declined → click Reopen
- **Expected:** Status = Requested

### TC-13: Undo
- **Steps:** Accept → click Undo
- **Expected:** Back to Requested

### TC-14: Summary view
- **Steps:** Open Summary view
- **Expected:** Match counts by status + total

### TC-15: Mobile layout
- **Steps:** Resize window to 360px width
- **Expected:** NavigationBar shown, no overlap

### TC-16: Desktop layout
- **Steps:** Resize window to 1280px width
- **Expected:** NavigationRail shown, no overlap

## 5. UAT (3 users)

| User | Task | Outcome | Comment |
|------|------|---------|---------|
| U1 | Register and take an assessment | | |
| U2 | Find a peer mentor | | |
| U3 | Request and complete a match | | |

## 6. After Testing

Fill in results in `docs/test_plan.md` and update the test summary report section with:
- pytest result: 56 passed
- ruff: All checks passed
- Coverage: run `pytest --cov=src --cov-report=term-missing`

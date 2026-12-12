# CodePeer — Test & Run Guide

## 1. Prerequisites

- Python 3.12+ installed
- Dependencies installed: `pip install -r requirements.txt`

## 2. Run the App

```bash
cd C:\Path\to\project\folder\
python main.py
```

Or with Flet (from the project root):
```bash
cd C:\Path\to\project\folder\
flet run
```

A desktop window opens. On first run, a SQLite database is created in your user data folder.

**Fastest way to test:** demo accounts are seeded automatically on first
run (empty database). Sign in as `demo.alice@codepeer.dev` / `demo1234`;
Bob (Python 95) and Carol (Python 85) are ready-made peers for TC-05, and
My Matches already contains a match in every status for TC-10…TC-13.
Re-seed or remove them any time with `python seed_demo.py` / `--reset`.

## 3. Automated Tests

```bash
cd C:\Path\to\project\folder\
python -m pytest -v        # 69 tests, all should pass
python -m ruff check .     # All checks passed
```

## 4. Manual System Test Cases

Open the app and walk through each scenario. Record results in `docs/test_plan.md`.

### TC-01: Register user
- **Steps:** Open app → Sign Up → enter name, email, password (min 8 chars), confirm, accept terms → click Sign Up
- **Expected:** Account created, success message, redirected to Sign In

### TC-02: Login wrong password
- **Steps:** Enter valid email + wrong password → click Sign In
- **Expected:** "Incorrect password. Please try again." error, no traceback

### TC-03: Create assessment score 95
- **Steps:** Login → Skill Assessments → select skill, enter score 95 → Save
- **Expected:** Assessment stored and listed with score 95

### TC-04: Score out of range
- **Steps:** Enter score 150 → Save
- **Expected:** Friendly error (score must be 0-100)

### TC-05: Suggest peers
- **Steps:** Register 3 users; each account records its own score for the same skill (90, 85, 70) in Assessments → login as learner → Find Peers → search the skill
- **Expected:** Up to 3 peers shown (80+ only), sorted by score descending

### TC-06: Self not suggested
- **Steps:** Learner has score 90 in skill, search peers
- **Expected:** Learner excluded from results

### TC-07: Blocked user excluded
- **Steps:** Report user B, then suggest peers for B's skill
- **Expected:** User B not in results

### TC-08: Request match
- **Steps:** Learner clicks "Request match" on a peer card
- **Expected:** Match persisted with status = Requested (visible in My Matches)

### TC-09: Requester cannot approve
- **Steps:** Service layer — requester attempts to accept own request (unit-tested in `tests/test_match_service.py`)
- **Expected:** SeparationOfDutiesError

### TC-10: Helper accepts
- **Steps:** Helper sets the status dropdown to Accepted
- **Expected:** Status = Accepted

### TC-11: Complete match
- **Steps:** Accepted → set status dropdown to Completed
- **Expected:** Status = Completed

### TC-12: Reopen declined
- **Steps:** Declined → set status dropdown to Requested
- **Expected:** Status = Requested

### TC-13: Undo
- **Steps:** Change status via dropdown (e.g. Accept) → click Undo on that card
- **Expected:** Previous status restored (Back to Requested)

### TC-14: Summary view
- **Steps:** Open Summary view
- **Expected:** Match counts by status + total

### TC-15: Mobile layout
- **Steps:** Resize window to 360px width
- **Expected:** NavigationBar shown, no overlap

### TC-16: Desktop layout
- **Steps:** Resize window to 1280px width
- **Expected:** Sidebar navigation shown, no overlap

## 5. UAT (3 users)

| User | Task | Outcome | Comment |
|------|------|---------|---------|
| U1 | Register and take an assessment | | |
| U2 | Find a peer mentor | | |
| U3 | Request and complete a match | | |

## 6. After Testing

Fill in results in `docs/test_plan.md` and update the test summary report section with:
- pytest result: 69 passed
- ruff: All checks passed
- Coverage: run `pytest --cov=src --cov-report=term-missing`

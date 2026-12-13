# Automated Test Evidence

Run against the local uncommitted working tree on 2026-12-13 (Asia/Manila), using the repository virtual environment:

```text
Python 3.13.2
pytest: 155 passed, 53 warnings in 78.56s
ruff: All checks passed!
pip check: No broken requirements found.
coverage total: 43% (1,300 of 3,020 statements covered)
```

Commands:

```powershell
.\.venv\Scripts\python.exe -m pytest -q --cov=src --cov-report=term --cov-report=xml:coverage.xml
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\python.exe -m pip check
```

The pytest warnings included unclosed SQLite connection `ResourceWarning`s and remain a test-hygiene item. The CI workflow targets Python 3.12, but this workstation has Python 3.13.2 only; run again on Python 3.12 and inspect the latest GitHub Actions run before stating CI-equivalent results. The detailed Cobertura report is `docs/evidence/coverage.xml`; it includes admin guard and session expiry/tamper tests.

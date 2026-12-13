# IAS Security Scan Evidence

Scanned the current working tree on 2026-12-13 using Bandit 1.9.4 and pip-audit 2.10.1, on Python 3.13.2.

| Report | Result | Details |
|---|---|---|
| `bandit_report.txt` | 9 findings: 3 low, 6 medium, 0 high | Bandit exits 1 when findings exist. See `bandit_triage.md` for line-by-line review; no finding was silently suppressed. |
| `pip_audit.txt` | No known vulnerabilities found | Full requirements/dependency resolution, including pinned dev scanners, against the advisory database; exit 0. `cryptography` was upgraded to pinned version 50.0.0 before this run. |

The initial environment-only scan also found vulnerable packages that are not in the project requirements (`pip`, `starlette`, pulled from an unrelated pre-existing local environment). The final saved report audits the project's requirements and their resolved dependency set, not the whole workstation environment.

Re-run after dependency or source changes:

```powershell
python -m bandit -r src -f txt -o security/bandit_report.txt
python -m pip_audit -r requirements.txt --format columns --progress-spinner off
```

Do not treat a non-zero Bandit result as clean; review findings and update the triage with the scan date and commit.

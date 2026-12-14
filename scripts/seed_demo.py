"""Seed or remove fictional demonstration records for a source checkout.

Run from the project root:
  python scripts/seed_demo.py [--admin] [--auditor] [--reset]
Prompts for the demo password interactively; there is no default password
in source, and the packaged app never runs this script. --admin creates
the demo administrator account (demo.admin@codepeer.dev); --auditor
creates the demo auditor account (demo.auditor@codepeer.dev); regular
sign-up never creates privileged accounts.
"""

import argparse
import sys
from getpass import getpass
from pathlib import Path

# Allow running as `python scripts/seed_demo.py` from the project root,
# where only scripts/ (not the project root) is on sys.path by default.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.data.demo_seed import (
    ADMIN_USER,
    AUDITOR_USER,
    DEMO_USERS,
    reset_demo,
    seed_admin,
    seed_auditor,
    seed_demo,
)


def main():
    """Seed demo data with a prompted password, or reset it with --reset."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reset", action="store_true", help="Remove demo records")
    parser.add_argument(
        "--admin", action="store_true",
        help="Also create the demo administrator account",
    )
    parser.add_argument(
        "--auditor", action="store_true",
        help="Also create the demo auditor account",
    )
    args = parser.parse_args()
    if args.reset:
        print(f"Removed demo data: {reset_demo()}")
        return

    password = getpass("Password for demo accounts (12+ characters): ")
    if args.admin:
        print(f"Admin seed summary: {seed_admin(password=password)}")
        print(f"Demo admin username: {ADMIN_USER[1]}")
    if args.auditor:
        print(f"Auditor seed summary: {seed_auditor(password=password)}")
        print(f"Demo auditor username: {AUDITOR_USER[1]}")
    print(f"Seed summary: {seed_demo(password=password)}")
    print("Demo usernames:")
    for _name, email in DEMO_USERS:
        print(f"  {email}")


if __name__ == "__main__":
    main()

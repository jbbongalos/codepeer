"""Seed or remove fictional demonstration records for a source checkout.

Run from the project root:  python scripts/seed_demo.py [--admin] [--reset]
Prompts for the demo password interactively; there is no default password
in source, and the packaged app never runs this script. --admin also
creates the demo administrator account (demo.admin@codepeer.dev) with
the prompted password; regular sign-up never creates admins.
"""

import argparse
import sys
from getpass import getpass
from pathlib import Path

# Allow running as `python scripts/seed_demo.py` from the project root,
# where only scripts/ (not the project root) is on sys.path by default.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.data.demo_seed import ADMIN_USER, DEMO_USERS, reset_demo, seed_admin, seed_demo


def main():
    """Seed demo data with a prompted password, or reset it with --reset."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reset", action="store_true", help="Remove demo records")
    parser.add_argument(
        "--admin", action="store_true",
        help="Also create the demo administrator account",
    )
    args = parser.parse_args()
    if args.reset:
        print(f"Removed demo data: {reset_demo()}")
        return

    password = getpass("Password for demo accounts (12+ characters): ")
    if args.admin:
        print(f"Admin seed summary: {seed_admin(password=password)}")
        print(f"Demo admin username: {ADMIN_USER[1]}")
    print(f"Seed summary: {seed_demo(password=password)}")
    print("Demo usernames:")
    for _name, email in DEMO_USERS:
        print(f"  {email}")


if __name__ == "__main__":
    main()

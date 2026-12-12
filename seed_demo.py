"""Seed or remove fictional demonstration records for a source checkout."""

import argparse
from getpass import getpass

from src.data.demo_seed import DEMO_USERS, reset_demo, seed_demo


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reset", action="store_true", help="Remove demo records")
    args = parser.parse_args()
    if args.reset:
        print(f"Removed demo data: {reset_demo()}")
        return

    password = getpass("Password for demo accounts (12+ characters): ")
    print(f"Seed summary: {seed_demo(password=password)}")
    print("Demo usernames:")
    for _name, email in DEMO_USERS:
        print(f"  {email}")


if __name__ == "__main__":
    main()

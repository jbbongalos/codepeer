"""Seed (or reset) the CodePeer demo dataset from the command line.

Usage:
    python seed_demo.py          # create demo accounts if missing
    python seed_demo.py --reset  # delete demo accounts and their data

Note: the app also seeds automatically on first run (empty database),
including in packaged builds — this script is for reseeding/resetting
by hand.

Demo logins (password ``demo1234`` for every account):
    demo.alice@codepeer.dev   demo.bob@codepeer.dev
    demo.carol@codepeer.dev   demo.dan@codepeer.dev
"""

import argparse
import os
import sys

# Same path bootstrap as main.py: app modules live under src/.
sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src")
)

from data.demo_seed import DEMO_PASSWORD, DEMO_USERS, reset_demo, seed_demo


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Delete demo users and their assessments/matches instead",
    )
    args = parser.parse_args()

    if args.reset:
        removed = reset_demo()
        print(f"Removed demo data: {removed}")
        return

    summary = seed_demo()
    print(f"Seed summary: {summary}")
    print(f"\nDemo logins (password for all: {DEMO_PASSWORD}):")
    for name, email in DEMO_USERS:
        print(f"  {email:<28} {name}")
    print(
        "\nStart the app with `flet run` or `python main.py`, "
        "then sign in as demo.alice@codepeer.dev."
    )


if __name__ == "__main__":
    main()

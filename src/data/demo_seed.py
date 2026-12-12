"""Seed synthetic demo accounts so CodePeer can be explored immediately.

Creates four demo users (password ``demo1234`` for all), four skills, a
score profile per user, and matches in every workflow status. Seeding is
idempotent: running it twice creates nothing the second time.
``reset_demo`` removes only the demo users and their data; real accounts
and the skill library are left untouched.
"""

try:
    from src.auth import hash_password
    from src.data.db import connect, create_schema
    from src.data.repository import (
        add_match,
        add_skill,
        add_user,
        get_skill_id,
        get_user_by_email,
        list_assessments,
        list_matches,
        save_assessment,
        update_match_status,
    )
except ImportError:  # Running with src/ itself on sys.path
    from auth import hash_password
    from data.db import connect, create_schema
    from data.repository import (
        add_match,
        add_skill,
        add_user,
        get_skill_id,
        get_user_by_email,
        list_assessments,
        list_matches,
        save_assessment,
        update_match_status,
    )

DEMO_PASSWORD = "demo1234"

DEMO_USERS = [
    ("Alice Rivera", "demo.alice@codepeer.dev"),
    ("Bob Santos", "demo.bob@codepeer.dev"),
    ("Carol Dela Cruz", "demo.carol@codepeer.dev"),
    ("Dan Kim", "demo.dan@codepeer.dev"),
]

DEMO_SKILLS = ["Python", "SQL", "Git", "JavaScript"]

# email -> [(skill, score), ...]  (80+ = eligible mentor in that skill)
DEMO_ASSESSMENTS = {
    "demo.alice@codepeer.dev": [
        ("Python", 45),
        ("SQL", 88),
        ("Git", 92),
        ("JavaScript", 38),
    ],
    "demo.bob@codepeer.dev": [
        ("Python", 95),
        ("SQL", 62),
        ("Git", 75),
        ("JavaScript", 90),
    ],
    "demo.carol@codepeer.dev": [
        ("Python", 85),
        ("SQL", 93),
        ("Git", 55),
        ("JavaScript", 70),
    ],
    "demo.dan@codepeer.dev": [
        ("Python", 72),
        ("SQL", 40),
        ("Git", 88),
        ("JavaScript", 96),
    ],
}

# (learner email, helper email, skill, final status)
DEMO_MATCHES = [
    ("demo.alice@codepeer.dev", "demo.bob@codepeer.dev", "Python", "Requested"),
    ("demo.carol@codepeer.dev", "demo.alice@codepeer.dev", "SQL", "Accepted"),
    ("demo.bob@codepeer.dev", "demo.alice@codepeer.dev", "Git", "Completed"),
    ("demo.alice@codepeer.dev", "demo.dan@codepeer.dev", "JavaScript", "Declined"),
]


def seed_demo(db_path: str | None = None) -> dict:
    """Create demo users/skills/scores/matches that don't exist yet.

    Returns a summary dict with ``*_created`` counts (0 when already seeded).
    """
    conn = connect(db_path)
    try:
        create_schema(conn)
        summary = {
            "users_created": 0,
            "assessments_created": 0,
            "matches_created": 0,
        }

        password_hash = hash_password(DEMO_PASSWORD)
        user_ids = {}
        for name, email in DEMO_USERS:
            existing = get_user_by_email(conn, email)
            if existing:
                user_ids[email] = existing["id"]
            else:
                user_ids[email] = add_user(conn, name, email, password_hash)
                summary["users_created"] += 1

        skill_ids = {}
        for skill in DEMO_SKILLS:
            skill_id = get_skill_id(conn, skill)
            if skill_id is None:
                skill_id = add_skill(conn, skill)
            skill_ids[skill] = skill_id

        for email, scores in DEMO_ASSESSMENTS.items():
            have = {
                a["skill_name"]
                for a in list_assessments(conn, user_ids[email])
            }
            for skill, score in scores:
                if skill not in have:
                    save_assessment(conn, user_ids[email], skill_ids[skill], score)
                    summary["assessments_created"] += 1

        for learner_email, helper_email, skill, status in DEMO_MATCHES:
            learner_id = user_ids[learner_email]
            helper_id = user_ids[helper_email]
            existing_pairs = {
                (m["helper_id"], m.get("skill_name"))
                for m in list_matches(conn, learner_id)
            }
            if (helper_id, skill) in existing_pairs:
                continue
            match_id = add_match(conn, learner_id, helper_id, skill_ids[skill])
            if status != "Requested":
                update_match_status(conn, match_id, status)
            summary["matches_created"] += 1

        return summary
    finally:
        conn.close()


def seed_if_empty(db_path: str | None = None) -> bool:
    """Seed demo data when the database has no users yet (first run).

    Called at app startup so packaged builds (where there is no CLI to
    run ``seed_demo.py``) still come with working demo accounts.
    Returns True when seeding happened.
    """
    conn = connect(db_path)
    try:
        create_schema(conn)
        row = conn.execute("SELECT COUNT(*) FROM users").fetchone()
        user_count = row[0] if row else 0
    finally:
        conn.close()
    if user_count:
        return False
    seed_demo(db_path)
    return True


def reset_demo(db_path: str | None = None) -> dict:
    """Delete demo users and their assessments/matches. Returns counts."""
    conn = connect(db_path)
    try:
        create_schema(conn)
        ids = []
        for _name, email in DEMO_USERS:
            user = get_user_by_email(conn, email)
            if user:
                ids.append(user["id"])
        removed = {"users": 0, "assessments": 0, "matches": 0}
        if ids:
            marks = ", ".join("?" for _ in ids)
            cur = conn.execute(
                f"DELETE FROM matches WHERE learner_id IN ({marks}) "
                f"OR helper_id IN ({marks})",
                (*ids, *ids),
            )
            removed["matches"] = cur.rowcount
            cur = conn.execute(
                f"DELETE FROM assessments WHERE user_id IN ({marks})", ids
            )
            removed["assessments"] = cur.rowcount
            cur = conn.execute(f"DELETE FROM users WHERE id IN ({marks})", ids)
            removed["users"] = cur.rowcount
            conn.commit()
        return removed
    finally:
        conn.close()

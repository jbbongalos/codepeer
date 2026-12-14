"""Seed synthetic demo accounts for source-based demonstrations.

Creates four demo users (using a caller-supplied password), four skills, a
score profile per user, and matches in every workflow status. Seeding is
idempotent: running it twice creates nothing the second time.
``reset_demo`` removes only the demo users and their data; real accounts
and the skill library are left untouched.
"""

if __package__ == "src.data":
    from src.auth import hash_password
    from src.data.db import connect, create_schema
    from src.data.repository import (
        add_match,
        add_skill,
        add_user,
        email_blind_index,
        get_skill_id,
        get_user_by_email,
        list_assessments,
        list_matches,
        redacted_email_for_hmac,
        save_assessment,
        update_match_status,
    )
else:  # Running with src/ itself on sys.path
    from auth import hash_password
    from data.db import connect, create_schema
    from data.repository import (
        add_match,
        add_skill,
        add_user,
        email_blind_index,
        get_skill_id,
        get_user_by_email,
        list_assessments,
        list_matches,
        redacted_email_for_hmac,
        save_assessment,
        update_match_status,
    )

ADMIN_USER = ("Demo Admin", "demo.admin@codepeer.dev")
AUDITOR_USER = ("Demo Auditor", "demo.auditor@codepeer.dev")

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


def seed_demo(db_path: str | None = None, password: str | None = None) -> dict:
    """Create demo users/skills/scores/matches that don't exist yet.

    Returns a summary dict with ``*_created`` counts (0 when already seeded).
    """
    if not password:
        raise ValueError(
            "seed_demo requires an explicit password; there is no default "
            "demo password in source."
        )
    if __package__ == "src.data":
        from src.security import crypto
        from src.security.auth import validate_password
    else:
        from security import crypto  # type: ignore
        from security.auth import validate_password  # type: ignore
    problems = validate_password(password)
    if problems:
        raise ValueError(problems[0])
    fernet = crypto.get_fernet(crypto.load_keys(db_path))
    conn = connect(db_path)
    try:
        create_schema(conn)
        summary = {
            "users_created": 0,
            "assessments_created": 0,
            "matches_created": 0,
        }

        password_hash = hash_password(password)
        user_ids = {}
        for name, email in DEMO_USERS:
            existing = get_user_by_email(conn, email)
            encrypted_email = crypto.encrypt_field(fernet, email)
            if existing:
                user_ids[email] = existing["id"]
                blind = email_blind_index(email)
                stored_email = (
                    redacted_email_for_hmac(blind) if blind else email
                )
                conn.execute(
                    "UPDATE users SET password_hash = ?, email = ?, "
                    "email_hmac = ?, email_encrypted = ?, "
                    "failed_login_attempts = 0, "
                    "locked_until = NULL, session_token = NULL, session_expires = NULL "
                    "WHERE id = ?",
                    (
                        password_hash,
                        stored_email,
                        blind,
                        encrypted_email,
                        existing["id"],
                    ),
                )
            else:
                user_ids[email] = add_user(
                    conn, name, email, password_hash,
                    email_encrypted=encrypted_email,
                )
                summary["users_created"] += 1
        conn.commit()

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

        conn.execute(
            "CREATE TABLE IF NOT EXISTS demo_seed_state "
            "(key TEXT PRIMARY KEY, value TEXT NOT NULL)"
        )
        conn.execute(
            "INSERT OR REPLACE INTO demo_seed_state (key, value) "
            "VALUES ('initialized', '1')"
        )
        conn.commit()
        return summary
    finally:
        conn.close()


def _seed_privileged(db_path, password, user, role, label):
    """Create (or update) a privileged demo account with the given role."""
    if not password:
        raise ValueError(
            f"seed_{label} requires an explicit password; there is no "
            "default privileged password in source."
        )
    if __package__ == "src.data":
        from src.security import crypto
        from src.security.auth import validate_password
    else:
        from security import crypto  # type: ignore
        from security.auth import validate_password  # type: ignore
    problems = validate_password(password)
    if problems:
        raise ValueError(problems[0])
    name, email = user
    fernet = crypto.get_fernet(crypto.load_keys(db_path))
    encrypted_email = crypto.encrypt_field(fernet, email)
    blind = email_blind_index(email)
    conn = connect(db_path)
    try:
        create_schema(conn)
        password_hash = hash_password(password)
        existing = get_user_by_email(conn, email)
        if existing:
            conn.execute(
                "UPDATE users SET password_hash = ?, email = ?, "
                "email_hmac = ?, email_encrypted = ?, role = ?, "
                "active = 1, failed_login_attempts = 0, locked_until = NULL, "
                "session_token = NULL, session_expires = NULL WHERE id = ?",
                (
                    password_hash,
                    redacted_email_for_hmac(blind) if blind else email,
                    blind,
                    encrypted_email,
                    role,
                    existing["id"],
                ),
            )
            created = False
        else:
            add_user(
                conn, name, email, password_hash,
                role=role, email_encrypted=encrypted_email,
            )
            created = True
        conn.commit()
        return {"email": email, "created": created}
    finally:
        conn.close()


def seed_admin(db_path: str | None = None, password: str | None = None) -> dict:
    """Create (or update) the demo administrator account.

    Explicit alternative to any sign-up elevation: regular registration
    always creates students, so an admin exists only when an operator
    runs this deliberately from source with a chosen password.
    """
    result = _seed_privileged(db_path, password, ADMIN_USER, "admin", "admin")
    return {"admin_email": result["email"], "created": result["created"]}


def seed_auditor(db_path: str | None = None, password: str | None = None) -> dict:
    """Create (or update) the demo auditor account (read-only oversight)."""
    result = _seed_privileged(
        db_path, password, AUDITOR_USER, "auditor", "auditor"
    )
    return {"auditor_email": result["email"], "created": result["created"]}


def seed_if_empty(db_path: str | None = None, password: str | None = None) -> bool:
    """Seed an empty database or repair a database containing only demo users.

    Source-run helper only: the packaged app must not call this (first run
    creates the administrator through the sign-up view, with no default
    password). ``password`` is required whenever seeding is needed.
    """
    conn = connect(db_path)
    try:
        create_schema(conn)
        rows = conn.execute(
            "SELECT email, email_hmac FROM users"
        ).fetchall()
        emails = {row["email"] for row in rows}
        state_table = conn.execute(
            "SELECT 1 FROM sqlite_master "
            "WHERE type = 'table' AND name = 'demo_seed_state'"
        ).fetchone()
        initialized = (
            state_table
            and conn.execute(
                "SELECT 1 FROM demo_seed_state WHERE key = 'initialized'"
            ).fetchone()
        )
    finally:
        conn.close()

    demo_emails = {email for _name, email in DEMO_USERS}
    demo_blinds = {email_blind_index(email) for email in demo_emails}
    only_demo = all(
        row["email"] in demo_emails or row["email_hmac"] in demo_blinds
        for row in rows
    )
    if emails and (not only_demo or initialized):
        return False
    if not password:
        raise ValueError(
            "seed_if_empty requires an explicit password; there is no "
            "default demo password in source."
        )
    seed_demo(db_path=db_path, password=password)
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
        state_table = conn.execute(
            "SELECT 1 FROM sqlite_master "
            "WHERE type = 'table' AND name = 'demo_seed_state'"
        ).fetchone()
        if state_table:
            conn.execute(
                "DELETE FROM demo_seed_state WHERE key = 'initialized'"
            )
            conn.commit()
        return removed
    finally:
        conn.close()

"""Permission checked account, skill, and report operations."""

import sqlite3

from src.auth import hash_password
from src.data import repository
from src.security import audit, crypto
from src.security.auth import validate_password
from src.security.rbac import require_permission
from src.services.validation import (
    boolean_value,
    display_name,
    email_address,
    positive_id,
    report_reason,
    score_value,
    skill_name,
    user_role,
)


def create_user(conn, actor_id: int, name: str, email: str, password: str, role="student"):
    """Create an account after checking the actor and password policy."""
    require_permission(conn, actor_id, "user.create")
    try:
        name = display_name(name)
        address = email_address(email)
    except TypeError as exc:
        raise ValueError(str(exc)) from exc
    role = user_role(role)
    if repository.get_user_by_email(conn, address):
        raise ValueError("An account with this email already exists.")
    problems = validate_password(password)
    if problems:
        raise ValueError(problems[0])
    encrypted_email = crypto.encrypt_field(crypto.get_fernet(crypto.load_keys()), address)
    user_id = repository.add_user(
        conn, name.strip(), address, hash_password(password), role,
        email_encrypted=encrypted_email,
    )
    audit.log_event(conn, actor_id, "user_created", "user", {"user_id": user_id, "role": role})
    return user_id


def assign_role(conn, actor_id: int, target_id: int, role: str):
    """Change an account role through the user management permission."""
    require_permission(conn, actor_id, "user.manage")
    target_id = positive_id(target_id, "User ID")
    role = user_role(role)
    _begin_admin_guard_transaction(conn)
    try:
        target = repository.get_user_by_id(conn, target_id)
        if target and target["active"] and target["role"] == "admin" and role != "admin":
            _require_another_active_admin(conn, target_id, actor_id)
        changed = repository.set_user_role(conn, target_id, role)
    except Exception:
        if conn.in_transaction:
            conn.rollback()
        raise
    if changed:
        audit.log_event(conn, actor_id, "user_role_changed", "user", {"user_id": target_id, "role": role})
    return changed


def set_user_active(conn, actor_id: int, target_id: int, active: bool):
    """Deactivate or reactivate an account through the user management gate."""
    require_permission(conn, actor_id, "user.manage")
    target_id = positive_id(target_id, "User ID")
    try:
        active = boolean_value(active, "Account status")
    except TypeError as exc:
        raise ValueError(str(exc)) from exc
    if actor_id == target_id and not active:
        audit.log_event(
            conn, actor_id, "admin_guard_denied", "user",
            {"user_id": target_id, "reason": "self_deactivation"},
        )
        raise ValueError("Administrators cannot deactivate their own account.")

    _begin_admin_guard_transaction(conn)
    try:
        target = repository.get_user_by_id(conn, target_id)
        if target and target["active"] and target["role"] == "admin" and not active:
            _require_another_active_admin(conn, target_id, actor_id)
        changed = repository.set_user_active(conn, target_id, active)
    except Exception:
        if conn.in_transaction:
            conn.rollback()
        raise
    if changed:
        audit.log_event(conn, actor_id, "user_active_changed", "user", {"user_id": target_id, "active": bool(active)})
    return changed


def _begin_admin_guard_transaction(conn):
    """Serialize administrator-count checks with the guarded account update."""
    if not conn.in_transaction:
        conn.execute("BEGIN IMMEDIATE")


def _require_another_active_admin(conn, target_id: int, actor_id: int) -> None:
    """Prevent demoting or disabling the final active administrator."""
    count = conn.execute(
        "SELECT COUNT(*) FROM users WHERE role = 'admin' AND active = 1 "
        "AND id != ?",
        (target_id,),
    ).fetchone()[0]
    if count < 1:
        audit.log_event(
            conn, actor_id, "admin_guard_denied", "user",
            {"user_id": target_id, "reason": "last_active_admin"},
        )
        raise ValueError("The last active administrator cannot be removed.")


def reset_password(conn, actor_id: int, target_id: int, new_password: str):
    """Reset a user's password through user.manage; revokes their session."""
    require_permission(conn, actor_id, "user.manage")
    target_id = positive_id(target_id, "User ID")
    problems = validate_password(new_password)
    if problems:
        raise ValueError(problems[0])
    changed = repository.set_user_password(
        conn, target_id, hash_password(new_password)
    )
    if changed:
        audit.log_event(
            conn, actor_id, "password_reset", "user", {"user_id": target_id}
        )
    return changed


def list_users_for_admin(conn, actor_id: int):
    """List users for the admin view; emails are masked for display."""
    require_permission(conn, actor_id, "user.manage")
    users = repository.list_users(conn)
    try:
        fernet = crypto.get_fernet(crypto.load_keys())
    except Exception:  # noqa: BLE001 - fall back to masking stored value
        fernet = None
    for user in users:
        plain = None
        if fernet is not None:
            plain = crypto.decrypt_field(fernet, user.get("email_encrypted"))
        user["email"] = crypto.mask_email(plain or user.get("email"))
        user.pop("email_encrypted", None)
        user.pop("email_hmac", None)
        user.pop("session_token", None)
        user.pop("session_expires", None)
    return users


def list_audit_events(conn, actor_id: int, limit=200):
    """Return audit events through the audit.view gate (auditor only)."""
    require_permission(conn, actor_id, "audit.view")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
        raise ValueError("Audit event limit must be a whole number from 1 to 500.")
    return audit.list_events(conn, limit=limit)


def verify_audit_chain(conn, actor_id: int):
    """Verify the audit HMAC chain through the audit.view gate."""
    require_permission(conn, actor_id, "audit.view")
    return audit.verify_chain(conn)


def create_backup(conn, actor_id: int, db_path=None):
    """Create a database backup through the security.backup gate."""
    require_permission(conn, actor_id, "security.backup")
    from src.data.db import backup_database

    if db_path is not None:
        from pathlib import Path

        if not isinstance(db_path, (str, Path)) or not str(db_path).strip():
            raise ValueError("Database path must be a non-empty file path.")
        if not Path(db_path).expanduser().is_file():
            raise ValueError("The database file to back up does not exist.")

    backup_path = backup_database(db_path)
    audit.log_event(
        conn, actor_id, "backup_created", "database",
        {"backup": backup_path.name},
    )
    return backup_path


def restore_backup(conn, actor_id: int, backup_path: str, db_path=None):
    """Restore the database through the security.backup gate.

    The restore-request audit entry is written before restoring; the
    restored snapshot replaces the live database, so that entry may not
    survive the restore (documented in the BIA/recovery doc).
    """
    require_permission(conn, actor_id, "security.backup")
    from src.data.db import restore_database

    if not isinstance(backup_path, str) or not backup_path.strip():
        raise ValueError("Select a backup file to restore.")
    from pathlib import Path

    source = Path(backup_path).expanduser()
    if not source.is_file():
        raise ValueError("The selected backup file does not exist.")

    # sqlite3.connect() accepts arbitrary files and can treat an empty file as
    # a new database. Validate the snapshot before restore_database() opens the
    # destination, otherwise a non-database file could replace live data.
    required_tables = {
        "users",
        "roles",
        "permissions",
        "role_permissions",
        "skills",
        "assessments",
        "matches",
        "reports",
        "audit_log",
    }
    # Backups created by backup_database() are encrypted at rest;
    # decrypt to a temp file for validation (legacy plaintext backups
    # are validated as-is).
    validate_path = source
    tmp_plain = None
    try:
        from cryptography.fernet import InvalidToken

        from src.security import crypto

        try:
            fernet = crypto.get_fernet(crypto.load_keys(db_path))
            plain = fernet.decrypt(source.read_bytes())
        except InvalidToken:
            plain = None
        if plain is not None:
            import tempfile

            with tempfile.NamedTemporaryFile(
                suffix=".db", delete=False
            ) as tmp:
                tmp.write(plain)
                tmp_plain = Path(tmp.name)
            validate_path = tmp_plain
        backup_conn = sqlite3.connect(
            f"{validate_path.resolve().as_uri()}?mode=ro", uri=True
        )
        try:
            integrity = backup_conn.execute("PRAGMA quick_check").fetchone()
            tables = {
                row[0]
                for row in backup_conn.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table'"
                )
            }
        finally:
            backup_conn.close()
    except (OSError, sqlite3.Error) as exc:
        raise ValueError("The selected file is not a valid CodePeer backup.") from exc
    finally:
        if tmp_plain is not None:
            tmp_plain.unlink(missing_ok=True)
    if integrity is None or integrity[0] != "ok" or not required_tables.issubset(tables):
        raise ValueError("The selected file is not a valid CodePeer backup.")

    audit.log_event(
        conn, actor_id, "restore_requested", "database",
        {"backup": source.name},
    )
    return restore_database(str(source), db_path)


def add_skill(conn, actor_id: int, name: str):
    """Add a skill only for a role with skill curation permission."""
    require_permission(conn, actor_id, "skill.create")
    try:
        name = skill_name(name)
    except TypeError as exc:
        raise ValueError(str(exc)) from exc
    if repository.get_skill_id(conn, name) is not None:
        raise ValueError("This skill is already in the library.")
    skill_id = repository.add_skill(conn, name)
    audit.log_event(conn, actor_id, "skill_created", "skill", {"skill_id": skill_id})
    return skill_id


def report_user(conn, actor_id: int, target_id: int, reason: str):
    """File a user report, preserving requester ownership and audit."""
    require_permission(conn, actor_id, "report.create")
    actor_id = positive_id(actor_id, "Reporter ID")
    target_id = positive_id(target_id, "Reported user ID")
    if actor_id == target_id:
        raise ValueError("You cannot report your own account.")
    if repository.get_user_by_id(conn, target_id) is None:
        raise ValueError("The selected user does not exist.")
    try:
        reason = report_reason(reason)
    except TypeError as exc:
        raise ValueError(str(exc)) from exc
    report_id = repository.add_report(conn, actor_id, target_id, reason)
    audit.log_event(conn, actor_id, "user_reported", "report", {"report_id": report_id, "target_id": target_id})
    return report_id


def moderate_report(conn, actor_id: int, report_id: int):
    """Resolve a report through the moderation permission."""
    require_permission(conn, actor_id, "report.moderate")
    report_id = positive_id(report_id, "Report ID")
    changed = repository.resolve_report(conn, report_id)
    if changed:
        audit.log_event(conn, actor_id, "report_resolved", "report", {"report_id": report_id})
    return changed


def create_assessment(conn, actor_id: int, owner_id: int, skill_id: int, score: int):
    """Create an assessment only for the authenticated actor's own account."""
    require_permission(conn, actor_id, "assessment.create")
    owner_id = positive_id(owner_id, "User ID")
    skill_id = positive_id(skill_id, "Skill ID")
    if actor_id != owner_id:
        raise PermissionError("Assessments may only be created for your own account.")
    try:
        score = score_value(score)
    except TypeError as exc:
        raise ValueError(str(exc)) from exc
    if not repository.skill_exists(conn, skill_id):
        raise ValueError("Select a skill from the skill library.")
    assessment_id = repository.save_assessment(conn, owner_id, skill_id, score)
    audit.log_event(conn, actor_id, "assessment_created", "assessment", {"assessment_id": assessment_id})
    return assessment_id

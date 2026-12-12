"""Permission checked account, skill, and report operations."""

from src.auth import hash_password
from src.data import repository
from src.security import audit
from src.security.auth import validate_password
from src.security.rbac import require_permission


def create_user(conn, actor_id: int, name: str, email: str, password: str, role="student"):
    """Create an account after checking the actor and password policy."""
    require_permission(conn, actor_id, "user.create")
    if role not in {"student", "helper", "admin", "auditor"}:
        raise ValueError("Unknown role")
    problems = validate_password(password)
    if problems:
        raise ValueError(problems[0])
    user_id = repository.add_user(conn, name.strip(), email.strip().lower(), hash_password(password), role)
    audit.log_event(conn, actor_id, "user_created", "user", {"user_id": user_id, "role": role})
    return user_id


def assign_role(conn, actor_id: int, target_id: int, role: str):
    """Change an account role through the user management permission."""
    require_permission(conn, actor_id, "user.manage")
    if role not in {"student", "helper", "admin", "auditor"}:
        raise ValueError("Unknown role")
    changed = repository.set_user_role(conn, target_id, role)
    if changed:
        audit.log_event(conn, actor_id, "user_role_changed", "user", {"user_id": target_id, "role": role})
    return changed


def set_user_active(conn, actor_id: int, target_id: int, active: bool):
    """Deactivate or reactivate an account through the user management gate."""
    require_permission(conn, actor_id, "user.manage")
    changed = repository.set_user_active(conn, target_id, active)
    if changed:
        audit.log_event(conn, actor_id, "user_active_changed", "user", {"user_id": target_id, "active": bool(active)})
    return changed


def add_skill(conn, actor_id: int, name: str):
    """Add a skill only for a role with skill curation permission."""
    require_permission(conn, actor_id, "skill.create")
    skill_id = repository.add_skill(conn, name.strip())
    audit.log_event(conn, actor_id, "skill_created", "skill", {"skill_id": skill_id})
    return skill_id


def report_user(conn, actor_id: int, target_id: int, reason: str):
    """File a user report, preserving requester ownership and audit."""
    require_permission(conn, actor_id, "report.create")
    if actor_id == target_id:
        raise ValueError("You cannot report your own account.")
    if not reason.strip():
        raise ValueError("Please provide a reason.")
    report_id = repository.add_report(conn, actor_id, target_id, reason.strip())
    audit.log_event(conn, actor_id, "user_reported", "report", {"report_id": report_id, "target_id": target_id})
    return report_id


def moderate_report(conn, actor_id: int, report_id: int):
    """Resolve a report through the moderation permission."""
    require_permission(conn, actor_id, "report.moderate")
    changed = repository.resolve_report(conn, report_id)
    if changed:
        audit.log_event(conn, actor_id, "report_resolved", "report", {"report_id": report_id})
    return changed


def create_assessment(conn, actor_id: int, owner_id: int, skill_id: int, score: int):
    """Create an assessment only for the authenticated actor's own account."""
    require_permission(conn, actor_id, "assessment.create")
    if actor_id != owner_id:
        raise PermissionError("Assessments may only be created for your own account.")
    if not 0 <= int(score) <= 100:
        raise ValueError("Score must be between 0 and 100.")
    assessment_id = repository.save_assessment(conn, owner_id, skill_id, int(score))
    audit.log_event(conn, actor_id, "assessment_created", "assessment", {"assessment_id": assessment_id})
    return assessment_id

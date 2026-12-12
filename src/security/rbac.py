"""Role-based access control for CodePeer (IAS Track B1 retrofit).

Permissions are data: roles and permissions live in the database and are
read on every check, so changing a role or deactivating a user takes
effect immediately (combined guide, Section 5.1 and IAS S3/S4).

This module is the single permission gate. Views and ViewModels must go
through the service layer, and service functions call has_permission()
here before touching the repository.
"""

import logging

if __package__ == "src.security":
    from src.data import repository
else:  # Running with src/ itself on sys.path
    from data import repository

logger = logging.getLogger("CodePeer")

# The permission catalogue mirrored in schema.sql. The database is the
# source of truth at runtime; this tuple only documents the contract and
# is used by the authorization matrix test to enumerate every role.
ALL_PERMISSIONS: tuple[str, ...] = (
    "assessment.create",
    "assessment.view_own",
    "assessment.view_all",
    "skill.create",
    "skill.view",
    "peer.find",
    "match.request",
    "match.respond",
    "match.complete",
    "match.view_own",
    "match.view_all",
    "report.create",
    "report.moderate",
    "user.create",
    "user.manage",
    "audit.view",
    "summary.view",
    "security.backup",
)

ALL_ROLES: tuple[str, ...] = ("student", "helper", "admin", "auditor")


class PermissionDeniedError(PermissionError):
    """Raised when a user lacks the permission for an operation."""


def get_permissions(conn, user_id: int) -> frozenset[str]:
    """Return the current permissions of a user, read fresh from the DB."""
    return repository.get_user_permissions(conn, user_id)


def has_permission(conn, user_id: int, permission: str) -> bool:
    """Return True if the user currently holds the given permission."""
    return permission in get_permissions(conn, user_id)


def require_permission(conn, user_id: int, permission: str) -> None:
    """Raise PermissionDeniedError unless the user holds the permission.

    Denials are written to the tamper-evident audit log as well as the
    application log (combined guide Section 5.1: OK and DENY entries),
    so forced-browsing / escalation attempts leave evidence.
    """
    if not has_permission(conn, user_id, permission):
        logger.warning(
            "Permission denied: user_id=%s permission=%s", user_id, permission
        )
        if isinstance(user_id, int):
            try:
                if __package__ == "src.security":
                    from src.security import audit
                else:  # Running with src/ itself on sys.path
                    from security import audit  # type: ignore
            except ImportError:  # pragma: no cover - audit always imports
                audit = None  # type: ignore
            if audit is not None:
                audit.log_event(
                    conn, user_id, "permission_denied", permission,
                    {"permission": permission},
                )
        raise PermissionDeniedError(
            f"User {user_id} does not have permission '{permission}'."
        )


def can_access_own_record(actor_id: int, owner_id: int) -> bool:
    """Ownership rule: users may only act on their own records."""
    return actor_id == owner_id

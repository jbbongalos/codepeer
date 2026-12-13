"""Admin view: user management and database backup/restore.

Every action goes through admin_service, which checks the actor's
permissions (user.manage / security.backup) from the database and writes
an audit entry. Hiding this view is a convenience only — the service
layer refuses unauthorized actors even if the view is shown.
"""

import logging
import sqlite3

import flet as ft

try:
    from services.admin_service import (
        assign_role,
        create_backup,
        list_users_for_admin,
        moderate_report,
        reset_password,
        restore_backup,
        set_user_active,
    )
    from services.read_service import list_reports_for_moderator
except ImportError:  # Running as src.views.admin (tests / source imports)
    from src.services.admin_service import (
        assign_role,
        create_backup,
        list_users_for_admin,
        moderate_report,
        reset_password,
        restore_backup,
        set_user_active,
    )
    from src.services.read_service import list_reports_for_moderator

try:
    from security.rbac import get_permissions
except ImportError:  # Running as src.views.admin (tests / source imports)
    from src.security.rbac import get_permissions

from utils.design_system import (
    SPACE_MD,
    SPACE_SM,
    SPACE_XL,
    avatar,
    chip,
    create_dropdown,
    create_text_field,
    divider,
    empty_state,
    get_dialog_style,
    get_snackbar_style,
    mono,
    page_header,
    page_layout,
    primary_button,
    secondary_button,
    section_title,
    text_body_small,
)

logger = logging.getLogger(__name__)
ROLES = ("student", "helper", "admin", "auditor")


def _has_permission(actor_id, permission) -> bool:
    """True when the actor currently holds ``permission``.

    Decides whether permission-gated sections are shown at all; the
    service layer re-checks the permission on every action regardless.
    """
    if not actor_id:
        return False
    try:
        from data.db import connect, create_schema
    except ImportError:
        from src.data.db import connect, create_schema
    conn = connect()
    try:
        create_schema(conn)
        return permission in get_permissions(conn, actor_id)
    except Exception:  # noqa: BLE001 - fail closed: hide the section
        return False
    finally:
        conn.close()


def _load_users(actor_id):
    """Return masked user rows, or None when the actor lacks user.manage."""
    from data.db import connect, create_schema

    conn = connect()
    try:
        create_schema(conn)
        try:
            return list_users_for_admin(conn, actor_id)
        except PermissionError:
            return None
    finally:
        conn.close()


def admin_view(page: ft.Page) -> ft.Container:
    """Return the Admin screen (user management + backup/restore)."""
    actor_id = getattr(page, "current_user_id", None)
    users_column = ft.Column(controls=[], spacing=SPACE_MD)
    reports_column = ft.Column(controls=[], spacing=SPACE_MD)

    def _snack(message):
        page.show_dialog(get_snackbar_style(message))
        page.update()

    def _run(action, success_message):
        """Run a gated service action on a fresh connection; report result."""
        from data.db import connect, create_schema

        conn = connect()
        try:
            create_schema(conn)
            action(conn)
        except PermissionError:
            _snack("You don't have permission to do that.")
            return False
        except (ValueError, sqlite3.Error, OSError, RuntimeError) as exc:
            _snack(f"Error: {exc}")
            return False
        finally:
            conn.close()
        _snack(success_message)
        return True

    def _reset_password_dialog(user):
        """Dialog to set a new password for ``user`` (id, masked email)."""
        password_input = create_text_field(
            label="New password (min 12 chars)",
            hint_text="Enter a new password",
            width=360,
            prefix_icon=ft.Icons.LOCK,
            password=True,
            can_reveal_password=True,
        )

        def save(e):
            new_password = password_input.value or ""
            if _run(
                lambda c: reset_password(c, actor_id, user["id"], new_password),
                f"Password reset for {user['display_name']}.",
            ):
                page.pop_dialog()
                _render_users()

        page.show_dialog(
            get_dialog_style(
                f"Reset password — {user['display_name']}",
                ft.Column(controls=[password_input], spacing=SPACE_MD, tight=True),
                actions=[
                    secondary_button(
                        "Cancel", height=44,
                        on_click=lambda e: page.pop_dialog(),
                    ),
                    primary_button(
                        "Save", icon=ft.Icons.SAVE, height=44, on_click=save
                    ),
                ],
                width=440,
            )
        )

    def _user_row(user):
        """One user row: identity, role dropdown, active toggle, reset."""
        # Styled like every other field in the app. A raw ft.Dropdown
        # renders with the default grey filled background in Flet 0.86
        # (the "grey box"); create_dropdown gives it the white field look.
        role_dropdown = create_dropdown(
            label="Role",
            hint_text=user["role"],
            width=150,
            options=[ft.DropdownOption(key=r, text=r) for r in ROLES],
            value=user["role"],
        )

        def on_role_change(e, uid=user["id"]):
            role = e.control.value
            if _run(
                lambda c: assign_role(c, actor_id, uid, role),
                "Role updated.",
            ):
                _render_users()

        role_dropdown.on_change = on_role_change
        active = bool(user["active"])

        def toggle_active(e, uid=user["id"], cur=active):
            if _run(
                lambda c: set_user_active(c, actor_id, uid, not cur),
                "User status updated.",
            ):
                _render_users()

        # Two stacked rows so nothing overflows at phone widths: identity
        # on the first line, controls (role/status/password) on the second.
        return ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        avatar(user["display_name"]),
                        ft.Column(
                            controls=[
                                ft.Text(
                                    user["display_name"], size=14,
                                    weight=ft.FontWeight.W_600,
                                ),
                                text_body_small(
                                    f"{user['email']} · "
                                    f"{'active' if active else 'inactive'}"
                                ),
                            ],
                            spacing=2,
                            expand=True,
                        ),
                        chip(user["role"]),
                    ],
                    spacing=SPACE_SM,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                ft.Row(
                    controls=[
                        role_dropdown,
                        secondary_button(
                            "Deactivate" if active else "Activate",
                            height=40,
                            on_click=toggle_active,
                        ),
                        secondary_button(
                            "Reset password",
                            height=40,
                            on_click=lambda e, u=user: _reset_password_dialog(u),
                        ),
                    ],
                    spacing=SPACE_SM,
                    wrap=True,
                ),
            ],
            spacing=SPACE_SM,
        )

    def _render_users():
        users = _load_users(actor_id)
        if users is None:
            users_column.controls = [
                empty_state(
                    ft.Icons.LOCK,
                    "Admin access required",
                    "Your role does not include user management "
                    "(user.manage). Ask an administrator.",
                )
            ]
            return
        users_column.controls = [_user_row(u) for u in users] or [
            text_body_small("No users yet.")
        ]

    def _render_reports():
        from data.db import connect, create_schema

        conn = connect()
        try:
            create_schema(conn)
            try:
                reports = list_reports_for_moderator(conn, actor_id)
            except PermissionError:
                reports = []
        finally:
            conn.close()

        def on_resolve(e, report_id):
            if _run(
                lambda c: moderate_report(c, actor_id, report_id),
                "Report resolved.",
            ):
                _render_reports()

        rows = []
        for report in reports:
            controls = [
                ft.Text(
                    f"{report['reporter_name']} → {report['reported_name']}: "
                    f"{report['reason']}",
                    size=13,
                    expand=True,
                ),
                chip(report["status"]),
            ]
            if report["status"] == "Open":
                controls.append(
                    secondary_button(
                        "Resolve", height=40,
                        on_click=lambda e, rid=report["id"]: on_resolve(e, rid),
                    )
                )
            rows.append(
                ft.Row(
                    controls=controls,
                    spacing=SPACE_SM,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                )
            )
        reports_column.controls = rows or [text_body_small("No reports.")]

    # No fixed width: a 520px field inside a wrapped Row squeezes/wraps
    # badly at narrower widths and can render as an empty grey box.
    # expand=True lets it fill its row instead.
    restore_input = create_text_field(
        label="Backup file path",
        hint_text="e.g. /path/to/codepeer.backup-1234567890.db",
        prefix_icon=ft.Icons.BACKUP,
    )
    restore_input.expand = True

    def on_backup(e):
        holder = {}

        def action(conn):
            holder["path"] = create_backup(conn, actor_id)

        if _run(action, f"Backup created: {holder.get('path', '')}"):
            _render_users()

    def on_restore(e):
        path = (restore_input.value or "").strip()
        if not path:
            _snack("Enter the backup file path first.")
            return

        def action(conn):
            restore_backup(conn, actor_id, path)

        if _run(action, "Database restored. Sign in again to continue."):
            _render_users()

    _render_users()
    _render_reports()

    # Permission-gated sections: Backup & restore needs security.backup,
    # the Reports queue needs report.moderate (service gates enforce both
    # regardless of visibility).
    can_backup = _has_permission(actor_id, "security.backup")
    can_moderate = _has_permission(actor_id, "report.moderate")

    content_controls = [
        page_header(
            "Admin",
            subtitle=(
                "Manage users, roles, passwords, and backups."
                if can_backup
                else "Manage users, roles, and passwords."
            ),
            eyebrow_text="// administration",
        ),
        section_title("01", "Users", "Roles and access take effect immediately."),
        users_column,
    ]
    if can_moderate:
        content_controls += [
            divider(),
            section_title(
                "02", "Reports", "Resolve user reports filed by learners.",
            ),
            reports_column,
        ]
    if can_backup:
        content_controls += [
            divider(),
            section_title(
                "03" if can_moderate else "02", "Backup & restore",
                "Backups are created in the user data folder.",
            ),
            primary_button(
                "Create backup", icon=ft.Icons.BACKUP,
                height=44, on_click=on_backup,
            ),
            ft.Row(
                controls=[
                    restore_input,
                    secondary_button(
                        "Restore", icon=ft.Icons.RESTORE,
                        height=44, on_click=on_restore,
                    ),
                ],
                spacing=SPACE_MD,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            mono(
                "Restoring replaces the live database with the backup "
                "snapshot; sign in again afterwards.",
                size=11,
            ),
        ]

    content = ft.Column(
        controls=content_controls,
        spacing=SPACE_XL,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )
    return page_layout(content, padding=SPACE_XL)

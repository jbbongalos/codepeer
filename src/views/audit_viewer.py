"""Audit viewer: read-only tamper-evident trail.

Only actors holding audit.view (the auditor role) can open this screen;
the service gate re-checks that permission from the database and the
HMAC chain is verified on every load. Administrators deliberately do
not hold audit.view (auditor independence).
"""

import logging

import flet as ft

try:
    from services.admin_service import list_audit_events, verify_audit_chain
except ImportError:  # Running as src.views.audit_viewer (tests / source)
    from src.services.admin_service import list_audit_events, verify_audit_chain

from utils.design_system import (
    SPACE_MD,
    SPACE_XL,
    chip,
    empty_state,
    mono,
    page_header,
    page_layout,
    section_title,
    text_body_small,
)

logger = logging.getLogger(__name__)


def audit_viewer_view(page: ft.Page) -> ft.Container:
    """Return the Audit Log screen, or an access-required notice."""
    from data.db import connect, create_schema

    actor_id = getattr(page, "current_user_id", None)
    conn = connect()
    try:
        create_schema(conn)
        try:
            events = list_audit_events(conn, actor_id)
            chain_ok = verify_audit_chain(conn, actor_id)
        except PermissionError:
            events = None
            chain_ok = False
    finally:
        conn.close()

    if events is None:
        content = ft.Column(
            controls=[
                page_header(
                    "Audit Log",
                    subtitle="Security trail and chain verification.",
                    eyebrow_text="// oversight",
                ),
                empty_state(
                    ft.Icons.LOCK,
                    "Auditor access required",
                    "Your role does not include audit.view. "
                    "Only the auditor role can open the trail.",
                ),
            ],
            spacing=SPACE_XL,
            scroll=ft.ScrollMode.AUTO,
            expand=True,
        )
        return page_layout(content, padding=SPACE_XL, page=page)

    rows = []
    for event in events[:200]:
        rows.append(
            ft.Row(
                controls=[
                    mono(str(event.get("created_at", "")), size=11),
                    ft.Text(
                        f"#{event['id']}  {event['actor_name'] or event['actor_id']}"
                        f"  {event['action']}",
                        size=13,
                        weight=ft.FontWeight.W_600,
                        expand=True,
                    ),
                    chip(str(event.get("target") or "-")),
                ],
                spacing=SPACE_MD,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            )
        )
    if not rows:
        rows = [text_body_small("No audit events yet.")]

    content = ft.Column(
        controls=[
            page_header(
                "Audit Log",
                subtitle="Every protected operation, newest first.",
                eyebrow_text="// oversight",
            ),
            ft.Row(
                controls=[
                    chip("HMAC chain: OK" if chain_ok else "HMAC chain: BROKEN"),
                    text_body_small(
                        "Verified against the audit key on load. "
                        "Editing or deleting any earlier entry breaks the chain."
                    ),
                ],
                spacing=SPACE_MD,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                wrap=True,
            ),
            section_title("01", "Events", f"{len(events)} entries"),
            ft.Column(controls=rows, spacing=SPACE_MD),
        ],
        spacing=SPACE_XL,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )
    return page_layout(content, padding=SPACE_XL, page=page)

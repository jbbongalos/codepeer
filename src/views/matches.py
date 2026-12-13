"""My Matches screen - shows match requests and status."""

import flet as ft

from utils import design_system as _ds
from utils.design_system import (
    BLUE_50,
    BLUE_600,
    BLUE_800,
    CORAL_DARK,
    RADIUS_FULL,
    RADIUS_MD,
    SPACE_LG,
    SPACE_MD,
    SPACE_SM,
    SPACE_XL,
    SPACE_XS,
    WEIGHT_BOLD,
    avatar,
    busy_state,
    card,
    chip,
    divider,
    empty_state,
    get_dialog_style,
    get_snackbar_style,
    mono,
    page_header,
    page_layout,
    primary_button,
    secondary_button,
    status_pill,
    stepper,
    text_button,
    text_title_large,
)

try:
    from services.db_match_service import (
        SeparationOfDutiesError,
        get_match_for_actor,
        list_matches_for_actor,
    )
    from services.db_match_service import (
        change_status as service_change_status,
    )
    from services.db_match_service import undo_status as service_undo_status
except ModuleNotFoundError:
    from src.services.db_match_service import (
        SeparationOfDutiesError,
        get_match_for_actor,
        list_matches_for_actor,
    )
    from src.services.db_match_service import (
        change_status as service_change_status,
    )
    from src.services.db_match_service import undo_status as service_undo_status

STATUSES = ["Requested", "Accepted", "Declined", "Completed"]


def matches_view(page: ft.Page) -> ft.Container:
    """Return the My Matches screen."""
    from data.db import connect, create_schema

    # Fail closed: never fall back to user 1 when there is no session.
    user_id = getattr(page, "current_user_id", None)

    # Fetch matches involving this user
    conn = connect()
    try:
        create_schema(conn)
        try:
            matches = list_matches_for_actor(conn, user_id, user_id)
        except PermissionError:
            matches = []  # fail closed: no session / no permission
    finally:
        conn.close()

    state = {"filter": "All", "last_match_id": None, "last_prev_status": None}

    def _apply_status_change(match_id: int, new_status: str):
        """Change a match status through the permission-checked service."""
        conn = connect()
        try:
            create_schema(conn)
            service_change_status(conn, match_id, new_status, user_id)
        finally:
            conn.close()

    def _undo_match_status(match_id: int, prior_status: str):
        """Undo a status change through the permission-checked service."""
        conn = connect()
        try:
            create_schema(conn)
            service_undo_status(conn, match_id, prior_status, user_id)
        finally:
            conn.close()

    def _undo_last_change(e):
        """Roll back the most recent status change made in this session.

        Goes through the service layer, which re-checks that the actor
        is a match party holding the permission for the restored state.
        """
        mid = state["last_match_id"]
        prev = state["last_prev_status"]
        if mid is None or prev is None:
            snack = get_snackbar_style(
                "Nothing to undo yet — change a status first."
            )
            page.show_dialog(snack)
            page.update()
            return
        try:
            with busy_state(page, e.control):
                _undo_match_status(mid, prev)
        except (SeparationOfDutiesError, ValueError, KeyError) as exc:
            snack = get_snackbar_style(str(exc), CORAL_DARK)
            page.show_dialog(snack)
            page.update()
            return
        except PermissionError:
            snack = get_snackbar_style(
                "You don't have permission to undo this change.",
                CORAL_DARK,
            )
            page.show_dialog(snack)
            page.update()
            return
        for m in matches:
            if m.get("id") == mid:
                m["status"] = prev
        state["last_match_id"] = None
        state["last_prev_status"] = None
        snack = get_snackbar_style(
            f"Undone — match #{mid} restored to {prev}.", BLUE_600
        )
        page.show_dialog(snack)
        render_filters()
        render_list()
        page.update()

    def _on_action(e, match_id, status):
        """Show the match details dialog (any status)."""
        conn = connect()
        try:
            create_schema(conn)
            try:
                match = get_match_for_actor(conn, user_id, match_id)
            except (PermissionError, KeyError):
                match = None
        finally:
            conn.close()

        if match:
            dialog = get_dialog_style(
                "Match Details",
                ft.Column(
                    controls=[
                        ft.Row(
                            controls=[
                                mono(
                                    "MATCH ID:",
                                    size=11,
                                    color=_ds.TEXT_TERTIARY,
                                ),
                                ft.Text(
                                    str(match["id"]),
                                    size=13,
                                    weight=ft.FontWeight.W_500,
                                    color=_ds.TEXT_PRIMARY,
                                ),
                            ],
                            spacing=SPACE_SM,
                        ),
                        ft.Row(
                            controls=[
                                mono(
                                    "LEARNER:",
                                    size=11,
                                    color=_ds.TEXT_TERTIARY,
                                ),
                                ft.Text(
                                    match["learner_name"],
                                    size=13,
                                    weight=ft.FontWeight.W_500,
                                    color=_ds.TEXT_PRIMARY,
                                ),
                            ],
                            spacing=SPACE_SM,
                        ),
                        ft.Row(
                            controls=[
                                mono(
                                    "HELPER:",
                                    size=11,
                                    color=_ds.TEXT_TERTIARY,
                                ),
                                ft.Text(
                                    match["helper_name"],
                                    size=13,
                                    weight=ft.FontWeight.W_500,
                                    color=_ds.TEXT_PRIMARY,
                                ),
                            ],
                            spacing=SPACE_SM,
                        ),
                        ft.Row(
                            controls=[
                                mono(
                                    "SKILL:",
                                    size=11,
                                    color=_ds.TEXT_TERTIARY,
                                ),
                                ft.Text(
                                    str(
                                        match.get("skill_name")
                                        or match.get("skill_id", "")
                                    ),
                                    size=13,
                                    weight=ft.FontWeight.W_500,
                                    color=_ds.TEXT_PRIMARY,
                                ),
                            ],
                            spacing=SPACE_SM,
                        ),
                        ft.Row(
                            controls=[
                                mono(
                                    "STATUS:",
                                    size=11,
                                    color=_ds.TEXT_TERTIARY,
                                ),
                                status_pill(match["status"]),
                            ],
                            spacing=SPACE_SM,
                            vertical_alignment=(
                                ft.CrossAxisAlignment.CENTER
                            ),
                        ),
                    ],
                    spacing=SPACE_MD,
                    tight=True,
                ),
                [
                    text_button(
                        "Close", on_click=lambda e: page.pop_dialog()
                    )
                ],
            )
            page.show_dialog(dialog)
        page.update()

    def _build_match_card(match):
        match_id = match.get("id", 0)
        learner_name = match.get("learner_name", "Learner")
        helper_name = match.get("helper_name", "Helper")
        skill = match.get("skill_name") or f"Skill #{match.get('skill_id', '')}"
        status = match.get("status", "Requested")

        def on_status_change(e, mid=match_id, curr=status, m=match):
            new_status = e.control.value
            try:
                # The service layer enforces transitions, permissions,
                # separation of duties, and writes the audit entry.
                with busy_state(page, e.control):
                    _apply_status_change(mid, new_status)
                state["last_match_id"] = mid
                state["last_prev_status"] = curr
                m["status"] = new_status
                snack = get_snackbar_style(
                    f"Status updated to {new_status}"
                )
                page.show_dialog(snack)
                render_filters()
                render_list()
            except (SeparationOfDutiesError, ValueError, KeyError) as exc:
                # Revert dropdown on invalid transition / SoD refusal
                e.control.value = curr
                snack = get_snackbar_style(str(exc), CORAL_DARK)
                page.show_dialog(snack)
            except PermissionError:
                e.control.value = curr
                snack = get_snackbar_style(
                    "You don't have permission to make this change.",
                    CORAL_DARK,
                )
                page.show_dialog(snack)
            page.update()

        def on_action(e, mid=match_id, curr=status):
            _on_action(e, mid, curr)

        if state["last_match_id"] == match_id:
            # This card was just changed — offer a real rollback.
            action_button = primary_button(
                "Undo",
                icon=ft.Icons.UNDO,
                on_click=_undo_last_change,
                height=40,
            )
        else:
            action_button = secondary_button(
                "View Details",
                icon=ft.Icons.VISIBILITY,
                on_click=on_action,
                height=40,
            )

        return card(
            ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            avatar(
                                learner_name,
                                size=48,
                                bg=BLUE_50,
                                fg=BLUE_800,
                            ),
                            ft.Icon(
                                ft.Icons.ARROW_FORWARD,
                                size=18,
                                color=_ds.TEXT_TERTIARY,
                            ),
                            avatar(
                                helper_name,
                                size=48,
                                bg=BLUE_50,
                                fg=BLUE_600,
                            ),
                            ft.Column(
                                controls=[
                                    ft.Row(
                                        controls=[
                                            text_title_large(
                                                f"{learner_name} → {helper_name}"
                                            ),
                                            chip(
                                                str(skill),
                                                bg=BLUE_50,
                                                fg=BLUE_600,
                                                icon=ft.Icons.PSYCHOLOGY,
                                            ),
                                        ],
                                        spacing=SPACE_SM,
                                        vertical_alignment=(
                                            ft.CrossAxisAlignment.CENTER
                                        ),
                                    ),
                                    stepper(status),
                                ],
                                spacing=SPACE_XS,
                                expand=True,
                            ),
                            status_pill(status),
                        ],
                        spacing=SPACE_MD,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    ft.Container(height=SPACE_SM),
                    divider(),
                    ft.Container(height=SPACE_SM),
                    ft.Row(
                        controls=[
                            mono(
                                "STATUS",
                                size=10,
                                color=_ds.TEXT_TERTIARY,
                                weight=WEIGHT_BOLD,
                            ),
                            ft.Dropdown(
                                value=status,
                                options=[
                                    ft.dropdown.Option(s) for s in STATUSES
                                ],
                                on_select=on_status_change,
                                width=160,
                                bgcolor=_ds.CARD,
                                border_color=_ds.BORDER,
                                focused_border_color=BLUE_600,
                                border_radius=RADIUS_MD,
                                border_width=1.5,
                                focused_border_width=2,
                                content_padding=ft.Padding(
                                    SPACE_SM, SPACE_XS, SPACE_SM, SPACE_XS
                                ),
                                text_size=13,
                            ),
                            ft.Container(expand=True),
                            action_button,
                        ],
                        spacing=SPACE_SM,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                ],
                spacing=SPACE_XS,
            )
        )

    # Filter chips + list containers (rebuilt by render_* below)
    filter_row = ft.Row(
        controls=[],
        spacing=SPACE_SM,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )
    list_container = ft.Column(spacing=SPACE_MD)

    def _counts():
        counts = {"All": len(matches)}
        for status in STATUSES:
            counts[status] = sum(
                1 for m in matches if m.get("status", "Requested") == status
            )
        return counts

    def _filter_chip(label):
        is_active = state["filter"] == label

        def _pick(e, f=label):
            state["filter"] = f
            render_filters()
            render_list()
            page.update()

        return ft.Container(
            content=chip(
                f"{label} · {_counts()[label]}",
                bg=BLUE_800 if is_active else BLUE_50,
                fg="#FFFFFF" if is_active else BLUE_800,
            ),
            on_click=_pick,
            ink=True,
            border_radius=RADIUS_FULL,
        )

    def render_filters():
        filter_row.controls = [
            _filter_chip(label) for label in ["All", *STATUSES]
        ]

    def render_list():
        if not matches:
            list_container.controls = [
                card(
                    empty_state(
                        ft.Icons.HANDSHAKE,
                        "No matches yet",
                        "Find peers on the 'Find Peers' page and send "
                        "match requests to start building your learning "
                        "connections.",
                    ),
                    padding=SPACE_XL,
                )
            ]
            return

        active = state["filter"]
        filtered = [
            m
            for m in matches
            if active == "All" or m.get("status", "Requested") == active
        ]
        if filtered:
            list_container.controls = [
                _build_match_card(m) for m in filtered
            ]
        else:
            list_container.controls = [
                card(
                    empty_state(
                        ft.Icons.SEARCH_OFF,
                        "Nothing here yet",
                        f"There are no matches with status '{active}' "
                        "right now.",
                    ),
                    padding=SPACE_XL,
                )
            ]

    render_filters()
    render_list()

    match_count_chip = chip(
        f"{len(matches)} match{'es' if len(matches) != 1 else ''}",
        bg=BLUE_50,
        fg=BLUE_800,
        icon=ft.Icons.HANDSHAKE,
    )

    content = ft.Column(
        controls=[
            page_header(
                "My Matches",
                subtitle="Requests involving you as learner or helper.",
                eyebrow_text="// matches",
                trailing=match_count_chip,
            ),
            ft.Container(height=SPACE_LG),
            filter_row,
            ft.Container(height=SPACE_LG),
            list_container,
        ],
        spacing=SPACE_XS,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )

    return page_layout(content, padding=SPACE_XL)

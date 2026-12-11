"""My Mentorships screen - shows match requests and status."""

import flet as ft

from viewmodels.match_workflow import change_status


def matches_view(page: ft.Page) -> ft.Column:
    """Return the My Mentorships screen."""
    from data.repository import list_matches

    # In a real app, we'd get the current user's ID from session/auth
    # For now, use a placeholder user_id
    user_id = 1

    # Fetch matches involving this user
    from data.db import connect, create_schema
    conn = connect()
    try:
        create_schema(conn)
        matches = list_matches(conn, user_id)
    finally:
        conn.close()

    # Build match cards
    match_cards = []
    for match in matches:
        match_id = match.get("id", 0)
        learner_name = match.get("learner_name", "Apprentice")
        helper_name = match.get("helper_name", "Mentor")
        skill = match.get("skill_id", "")
        status = match.get("status", "Requested")

        # Color code status
        status_colors = {
            "Requested": ft.Colors.ORANGE_600,
            "Accepted": ft.Colors.GREEN_600,
            "Declined": ft.Colors.RED_600,
            "Completed": ft.Colors.BLUE_600,
        }
        status_color = status_colors.get(status, ft.Colors.GREY_600)

        match_cards.append(
            ft.Card(
                content=ft.Container(
                    content=ft.Column(
                        controls=[
                            ft.ListTile(
                                title=ft.Text(f"{learner_name} ↔ {helper_name}"),
                                subtitle=ft.Text(f"Skill: {skill}"),
                                leading=ft.Icon(ft.Icons.HANDSHAKE, color=status_color),
                            ),
                            ft.Row(
                                controls=[
                                    ft.Text("Status:", weight=ft.FontWeight.BOLD),
                                    ft.Dropdown(
                                        value=status,
                                        options=[
                                            ft.dropdown.Option("Requested"),
                                            ft.dropdown.Option("Accepted"),
                                            ft.dropdown.Option("Declined"),
                                            ft.dropdown.Option("Completed"),
                                        ],
                                        on_change=lambda e, mid=match_id, curr=status:
                                            change_status(e, mid, curr),
                                        width=120,
                                    ),
                                    ft.ElevatedButton(
                                        "Undo" if status != "Completed" else "View",
                                        on_click=lambda e, mid=match_id: _on_undo(e, mid),
                                    ),
                                ],
                                spacing=8,
                            ),
                        ],
                        spacing=8,
                    ),
                    padding=16,
                ),
                elevation=2,
            )
        )

    return ft.Column(
        controls=[
            ft.Text("My Mentorships", size=24, weight=ft.FontWeight.BOLD),
            ft.Text(
                "Requests involving you as mentor or apprentice.",
                size=14,
                color=ft.Colors.GREY_600,
            ),
            ft.Divider(height=24),
            ft.Text(
                f"Found {len(matches)} mentorship request(s)",
                size=16,
                weight=ft.FontWeight.W_500,
            ),
            ft.Divider(height=24),
            ft.Column(
                controls=match_cards,
                spacing=16,
                scroll=ft.ScrollMode.AUTO,
            ),
        ],
        expand=True,
        scroll=ft.ScrollMode.AUTO,
    )


def _on_undo(e, match_id):
    """Handle undo button click."""
    e.page.snack_bar = ft.SnackBar(
        content=ft.Text(f"Action for match {match_id}"),
        action="OK",
    )
    e.page.snack_bar.open = True
    e.page.update()

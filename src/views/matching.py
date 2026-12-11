"""Mentor matching view - find mentors based on skill scores."""

import flet as ft
from utils.ui_helpers import close_dlg as _close_dlg

from viewmodels import MatchingViewModel


def matching_view(page: ft.Page) -> ft.Column:
    """Return the Find Mentors screen."""
    matching_vm = MatchingViewModel(page)

    # Search form
    skill_input = ft.TextField(
        label="Skill Name",
        hint_text="e.g., Python, SQL, Git",
        width=400,
    )

    learner_input = ft.TextField(
        label="Your User ID",
        hint_text="e.g., 1",
        width=200,
        keyboard_type=ft.KeyboardType.NUMBER,
    )

    blocked_ids_input = ft.TextField(
        label="Blocked Mentors (comma separated IDs)",
        hint_text="e.g., 2, 3",
        width=400,
    )

    def show_results(e):
        skill_name = skill_input.value.strip()
        if not skill_name:
            page.snack_bar = ft.SnackBar(
                content=ft.Text("Please enter a skill name"),
                action="OK",
            )
            page.snack_bar.open = True
            page.update()
            return

        try:
            learner_id = int(learner_input.value.strip())
        except ValueError:
            page.snack_bar = ft.SnackBar(
                content=ft.Text("Please enter a valid user ID"),
                action="OK",
            )
            page.snack_bar.open = True
            page.update()
            return

        blocked_ids = frozenset()
        if blocked_ids_input.value.strip():
            try:
                blocked_ids = frozenset(
                    int(item.strip())
                    for item in blocked_ids_input.value.split(",")
                    if item.strip()
                )
            except ValueError:
                page.snack_bar = ft.SnackBar(
                    content=ft.Text("Invalid blocked users format"),
                    action="OK",
                )
                page.snack_bar.open = True
                page.update()
                return

        suggestions = matching_vm.suggest_peers(
            learner_id=learner_id,
            skill_name=skill_name,
            blocked_ids=blocked_ids,
        )

        result_controls = []
        if suggestions:
            for suggestion in suggestions:
                mentor_id = suggestion.get("user_id")

                def on_request(e, mid=mentor_id):
                    _request_mentorship(e, mid, skill_name)

                result_controls.append(
                    ft.Card(
                        content=ft.Container(
                            content=ft.Row(
                                controls=[
                                    ft.Icon(ft.Icons.SCHOOL, size=24, color=ft.Colors.BLUE_600),
                                    ft.Column(
                                        controls=[
                                            ft.Text(
                                                f"{suggestion.get('display_name', 'Mentor')}",
                                                weight=ft.FontWeight.BOLD,
                                                size=16,
                                            ),
                                            ft.Text(
                                                f"Skill: {suggestion.get('skill_name', '')}",
                                                size=14,
                                                color=ft.Colors.GREY_600,
                                            ),
                                            ft.Text(
                                                f"Score: {suggestion.get('score', 0)}",
                                                size=14,
                                                color=ft.Colors.GREY_600,
                                            ),
                                        ],
                                        spacing=4,
                                    ),
                                    ft.ElevatedButton(
                                        "Request Mentorship",
                                        icon=ft.Icons.SEND,
                                        on_click=on_request,
                                    ),
                                ],
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                spacing=16,
                            ),
                            padding=16,
                        ),
                    )
                )
        else:
            result_controls.append(
                ft.Text(
                    "No eligible mentors found for this skill. "
                    "Try a different skill or lower the score threshold.",
                    size=14,
                    color=ft.Colors.GREY_600,
                )
            )

        page.open(
            ft.AlertDialog(
                title=ft.Text("Mentor Suggestions"),
                content=ft.Column(
                    controls=result_controls,
                    width=600,
                    scroll=ft.ScrollMode.AUTO,
                ),
                actions=[
                    ft.TextButton("Close", on_click=lambda e: page.close_dialog()),
                ],
            )
        )

    def _request_mentorship(e, mentor_id, skill_name):
        """Request mentorship from a mentor."""
        page.snack_bar = ft.SnackBar(
            content=ft.Text(f" Mentorship request sent to mentor {mentor_id} for {skill_name}!"),
            action="OK",
        )
        page.snack_bar.open = True
        page.close_dialog()
        page.update()

    return ft.Column(
        controls=[
            ft.Text("Find a Mentor", size=24, weight=ft.FontWeight.BOLD),
            ft.Text(
                "Search for mentors who can help you learn a new skill. "
                "Mentors must have a score of 80+ in the skill.",
                size=14,
                color=ft.Colors.GREY_600,
            ),
            ft.Divider(height=24),
            ft.Row(
                controls=[
                    skill_input,
                    learner_input,
                    blocked_ids_input,
                ],
                spacing=12,
                wrap=True,
            ),
            ft.Divider(height=24),
            ft.ElevatedButton(
                "Find Mentors",
                on_click=show_results,
                width=200,
                icon=ft.Icons.SEARCH,
            ),
        ],
        expand=True,
        scroll=ft.ScrollMode.AUTO,
    )

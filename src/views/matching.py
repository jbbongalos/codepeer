"""Find Peers view - search for mentors based on skill scores."""

import flet as ft

from utils import design_system as _ds
from utils.design_system import (
    BLUE_50,
    BLUE_200,
    BLUE_400,
    BLUE_600,
    BLUE_800,
    CORAL_DARK,
    CORAL_TINT,
    RADIUS_FULL,
    SPACE_LG,
    SPACE_MD,
    SPACE_SM,
    SPACE_XL,
    SPACE_XS,
    TEXT_ON_DARK_DIM,
    WEIGHT_BOLD,
    avatar,
    busy_state,
    card,
    chip,
    clamp_width,
    create_text_field,
    dark_panel,
    empty_state,
    get_dialog_style,
    get_snackbar_style,
    icon_box,
    is_compact,
    loading_indicator,
    mono,
    page_header,
    page_layout,
    primary_button,
    score_badge,
    score_bar,
    secondary_button,
    text_title_large,
)
from viewmodels import MatchingViewModel

QUICK_SKILLS = ["Python", "SQL", "Git", "JavaScript", "Java", "C++"]

# Cycling (bg, fg) pairs for peer avatars, down the blue ramp.
AVATAR_PALETTE = [
    (BLUE_50, BLUE_800),
    (BLUE_200, BLUE_800),
    (BLUE_50, BLUE_600),
    (CORAL_TINT, CORAL_DARK),
    (BLUE_200, BLUE_600),
]

TIPS = [
    "• Be specific with skill names (e.g., 'Python' not 'Programming')",
    (
        "• Searches run as you, the signed-in user — your past peers are "
        "hidden automatically"
    ),
    "• A request is saved instantly; track it under My Matches",
]


def matching_view(page: ft.Page) -> ft.Container:
    """Return the Find Peers screen."""
    matching_vm = MatchingViewModel(page)

    # The signed-in user is always the learner — no ID typing.
    learner_id = getattr(page, "current_user_id", None)
    compact = is_compact(page)

    skill_input = create_text_field(
        label="Skill Name",
        hint_text="e.g., Python, SQL, Git",
        prefix_icon=ft.Icons.PSYCHOLOGY,
    )

    def _placeholder():
        """Code-window style resting state for the results area."""
        return dark_panel(
            ft.Row(
                controls=[
                    mono("$", size=13, color=BLUE_400, weight=WEIGHT_BOLD),
                    # expand so the long line wraps inside the panel
                    # instead of running off its right edge
                    mono(
                        "run a search — peers scoring 80+ in your skill "
                        "will appear here",
                        size=13,
                        color=TEXT_ON_DARK_DIM,
                        expand=True,
                    ),
                ],
                spacing=SPACE_SM,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=SPACE_LG,
        )

    # Inline results live here (no modal dialog).
    results_container = ft.Column(
        controls=[_placeholder()],
        spacing=SPACE_MD,
    )

    def _request_mentorship(
        e, mentor_id, skill_name, mentor_name, button=None, indicator=None
    ):
        """Persist a match request through the ViewModel/service."""
        with busy_state(page, button, indicator):
            try:
                matching_vm.request_match(learner_id, mentor_id, skill_name)
            except PermissionError:
                snack = get_snackbar_style(
                    "You don't have permission to send this request.",
                    CORAL_DARK,
                )
            except ValueError as exc:
                snack = get_snackbar_style(str(exc), CORAL_DARK)
            else:
                snack = get_snackbar_style(
                    f"Request sent to {mentor_name} for {skill_name}!",
                    BLUE_600,
                )
        page.show_dialog(snack)
        page.update()

    def _report_dialog(mentor_id, mentor_name):
        """Dialog to report a peer; filing goes through the service gate."""
        reason_input = create_text_field(
            label="Reason",
            hint_text="Why are you reporting this peer?",
            width=clamp_width(page, 360),
            prefix_icon=ft.Icons.FLAG,
        )

        def submit(e):
            reason = (reason_input.value or "").strip()
            if not reason:
                snack = get_snackbar_style(
                    "Please provide a reason.", CORAL_DARK
                )
                page.show_dialog(snack)
                page.update()
                return
            try:
                try:
                    from services.admin_service import report_user
                except ImportError:
                    from src.services.admin_service import report_user
                from data.db import connect, create_schema

                conn = connect()
                try:
                    create_schema(conn)
                    report_user(conn, learner_id, mentor_id, reason)
                finally:
                    conn.close()
                snack = get_snackbar_style(
                    f"Report submitted for {mentor_name}.", BLUE_600
                )
            except PermissionError:
                snack = get_snackbar_style(
                    "You don't have permission to file reports.",
                    CORAL_DARK,
                )
            except (ValueError, OSError, RuntimeError) as exc:
                snack = get_snackbar_style(f"Error: {exc}", CORAL_DARK)
            page.show_dialog(snack)
            page.pop_dialog()
            page.update()

        page.show_dialog(
            get_dialog_style(
                f"Report {mentor_name}",
                ft.Column(
                    controls=[reason_input], spacing=SPACE_MD, tight=True
                ),
                actions=[
                    secondary_button(
                        "Cancel", height=44,
                        on_click=lambda e: page.pop_dialog(),
                    ),
                    primary_button(
                        "Submit report", icon=ft.Icons.FLAG,
                        height=44, on_click=submit,
                    ),
                ],
                width=440,
                page=page,
            )
        )

    def _peer_card(suggestion, index, skill_name):
        display_name = suggestion.get("display_name", "Peer")
        mentor_id = suggestion.get("user_id")
        score = int(suggestion.get("score", 0) or 0)
        bg, fg = AVATAR_PALETTE[index % len(AVATAR_PALETTE)]

        def on_request(e, mid=mentor_id, name=display_name):
            _request_mentorship(
                e, mid, skill_name, name, request_btn, request_busy
            )

        request_btn = primary_button(
            "Request match",
            icon=ft.Icons.SEND,
            on_click=on_request,
            height=40,
        )
        request_busy = ft.Row(
            controls=[loading_indicator(size=18)],
            visible=False,
        )

        return card(
            ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            mono(
                                f"#{index + 1}",
                                size=13,
                                color=BLUE_600,
                                weight=WEIGHT_BOLD,
                            ),
                            avatar(display_name, size=48, bg=bg, fg=fg),
                            ft.Column(
                                controls=[
                                    ft.Row(
                                        controls=[
                                            text_title_large(display_name),
                                            chip(
                                                suggestion.get("skill_name", ""),
                                                bg=BLUE_50,
                                                fg=BLUE_800,
                                                icon=ft.Icons.PSYCHOLOGY,
                                            ),
                                        ],
                                        spacing=SPACE_SM,
                                        run_spacing=SPACE_XS,
                                        wrap=True,
                                        vertical_alignment=(
                                            ft.CrossAxisAlignment.CENTER
                                        ),
                                    ),
                                    ft.Row(
                                        controls=[
                                            score_bar(score),
                                            score_badge(score),
                                        ],
                                        spacing=SPACE_MD,
                                        vertical_alignment=(
                                            ft.CrossAxisAlignment.CENTER
                                        ),
                                    ),
                                ],
                                spacing=SPACE_XS,
                                expand=True,
                            ),
                        ],
                        spacing=SPACE_MD,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    ft.Row(
                        controls=[
                            request_btn,
                            request_busy,
                            secondary_button(
                                "Report",
                                icon=ft.Icons.FLAG,
                                height=40,
                                on_click=lambda e, mid=mentor_id, name=display_name: (
                                    _report_dialog(mid, name)
                                ),
                            ),
                        ],
                        spacing=SPACE_MD,
                        run_spacing=SPACE_MD,
                        wrap=True,
                    ),
                ],
                spacing=SPACE_MD,
            )
        )

    def _clear(e):
        skill_input.value = ""
        results_container.controls = [_placeholder()]
        page.update()

    def show_results(e):
        skill_name = skill_input.value.strip() if skill_input.value else ""
        if not skill_name:
            snack = get_snackbar_style("Please enter a skill name", BLUE_600)
            page.show_dialog(snack)
            page.update()
            return

        # Blocked peers come from open reports in the database, not input.
        suggestions = matching_vm.find_peers(
            learner_id=learner_id,
            skill_name=skill_name,
        )

        if suggestions:
            results_container.controls = [
                _peer_card(suggestion, index, skill_name)
                for index, suggestion in enumerate(suggestions)
            ]
        else:
            results_container.controls = [
                card(
                    empty_state(
                        ft.Icons.SEARCH_OFF,
                        "No eligible peers found",
                        "Try a different skill or check if peers have "
                        "scores of 80+ in this skill.",
                    ),
                    padding=SPACE_XL,
                )
            ]
        page.update()

    def _quick_chip(skill):
        def _pick(e, s=skill):
            skill_input.value = s
            show_results(e)

        return ft.Container(
            content=chip(skill, bg=BLUE_50, fg=BLUE_600),
            on_click=_pick,
            ink=True,
            border_radius=RADIUS_FULL,
        )

    # Search panel. On phone widths the input + button row squeezes the
    # input to a sliver, so stack them (full-width button) instead.
    find_button = primary_button(
        "Find Peers",
        icon=ft.Icons.SEARCH,
        on_click=show_results,
        height=48,
        expand=compact,
    )
    if compact:
        search_controls = ft.Column(
            controls=[
                ft.Container(content=skill_input),
                ft.Row(controls=[find_button], spacing=0),
            ],
            spacing=SPACE_MD,
        )
    else:
        search_controls = ft.Row(
            controls=[
                ft.Container(content=skill_input, expand=True),
                find_button,
            ],
            spacing=SPACE_MD,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )
    search_panel = card(
        ft.Column(
            controls=[
                search_controls,
                # wrap: label + six chips + Clear exceed a phone width;
                # without wrap the last chips spill off the right edge.
                ft.Row(
                    controls=[
                        mono(
                            "QUICK SKILLS",
                            size=10,
                            color=_ds.TEXT_TERTIARY,
                            weight=WEIGHT_BOLD,
                        ),
                        *[_quick_chip(skill) for skill in QUICK_SKILLS],
                        secondary_button(
                            "Clear",
                            icon=ft.Icons.CLEAR,
                            on_click=_clear,
                            height=40,
                        ),
                    ],
                    spacing=SPACE_SM,
                    run_spacing=SPACE_SM,
                    wrap=True,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
            ],
            spacing=SPACE_MD,
        )
    )

    # Tips strip
    tips_section = card(
        ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        icon_box(
                            ft.Icons.LIGHTBULB,
                            BLUE_50,
                            BLUE_800,
                            size=36,
                            icon_size=18,
                        ),
                        text_title_large("Tips for better matches"),
                    ],
                    spacing=SPACE_MD,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                *[mono(tip, size=11, color=_ds.TEXT_TERTIARY) for tip in TIPS],
            ],
            spacing=SPACE_SM,
        )
    )

    content = ft.Column(
        controls=[
            page_header(
                "Find your pair",
                subtitle=(
                    "Search for peers who can help you learn a new skill. "
                    "Peers must have a score of 80+ in the skill to be "
                    "eligible."
                ),
                eyebrow_text="// matching",
            ),
            ft.Container(height=SPACE_XL),
            search_panel,
            ft.Container(height=SPACE_LG),
            results_container,
            ft.Container(height=SPACE_XL),
            tips_section,
        ],
        spacing=SPACE_XS,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )

    return page_layout(content, padding=SPACE_XL, page=page)

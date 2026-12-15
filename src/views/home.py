"""Home/dashboard view for CodePeer - student-to-student peer matching."""

import flet as ft

from utils import design_system as _ds
from utils.design_system import (
    BLUE_50,
    BLUE_400,
    BLUE_600,
    BLUE_800,
    CODE_ACCENT,
    CODE_COMMENT,
    CODE_FN,
    CODE_PLAIN,
    CODE_STRING,
    RADIUS_FULL,
    RADIUS_MD,
    SPACE_LG,
    SPACE_MD,
    SPACE_SM,
    SPACE_XL,
    SPACE_XS,
    TEXT_ON_DARK_DIM,
    accent_button,
    card,
    code_window,
    dark_panel,
    eyebrow,
    icon_box,
    mono,
    page_layout,
    score_badge,
    score_bar,
    section_title,
    stat_card,
    switch_to,
    text_body_medium,
)
from viewmodels import AssessmentViewModel

try:
    from viewmodels.shared_state import observe_shared_data
except ImportError:
    from src.viewmodels.shared_state import observe_shared_data


def home_view(page: ft.Page) -> ft.Container:
    """Return the Home dashboard screen."""

    # ---- Real counts from the local workspace -------------------------
    user_count = 0
    skill_count = 0
    all_assessments = []
    vm = None
    try:
        vm = AssessmentViewModel(page)
        user_count = len(vm.users)
        skill_count = len(vm.skills)
        all_assessments = list(vm.assessments.values())
    except Exception:  # noqa: BLE001 - fall back to zero counts
        user_count = 0
        skill_count = 0
        all_assessments = []

    my_assessments = list(vm.my_assessments) if vm is not None else []
    top_gaps = my_assessments[:5]

    # ---- Hero ----------------------------------------------------------
    hero_code = code_window(
        "pair_session.py",
        lines=[
            [
                ("learner = ", CODE_PLAIN),
                ("me", CODE_FN),
                ("()", CODE_PLAIN),
            ],
            [
                ("gap = ", CODE_PLAIN),
                ("weakest_skill", CODE_FN),
                ("()", CODE_PLAIN),
            ],
            [
                ("peers = ", CODE_PLAIN),
                ("find_peers", CODE_ACCENT),
                ("(gap, min_score=", CODE_PLAIN),
                ("80", CODE_STRING),
                (")", CODE_PLAIN),
            ],
            [("# 3 pairs suggested", CODE_COMMENT)],
        ],
        width=340,
    )
    if page.width is not None and page.width < 900:
        hero_code.visible = False

    outline_button = ft.ElevatedButton(
        "Record an assessment",
        icon=ft.Icons.ASSESSMENT,
        on_click=lambda e: switch_to(page, 3),
        height=50,
        style=ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=RADIUS_FULL),
            side={
                "": ft.BorderSide(1.5, "#FFFFFF"),
                "hovered": ft.BorderSide(1.5, BLUE_400),
            },
            bgcolor={
                "": "#00000000",
                "hovered": "#1FFFFFFF",
            },
            color="#FFFFFF",
            elevation=0,
            text_style=ft.TextStyle(
                size=14,
                weight=ft.FontWeight.W_600,
            ),
        ),
    )

    hero = dark_panel(
        content=ft.Row(
            controls=[
                ft.Column(
                    controls=[
                        eyebrow("// dashboard", color="#A3B7CA"),
                        ft.Container(height=SPACE_SM),
                        ft.Text(
                            "Pair up.",
                            size=36,
                            weight=ft.FontWeight.BOLD,
                            color="#FFFFFF",
                        ),
                        ft.Row(
                            controls=[
                                ft.Text(
                                    "Level ",
                                    size=36,
                                    weight=ft.FontWeight.BOLD,
                                    color="#FFFFFF",
                                ),
                                ft.Text(
                                    "up.",
                                    size=36,
                                    weight=ft.FontWeight.BOLD,
                                    color="#A3B7CA",
                                ),
                            ],
                            spacing=0,
                            tight=True,
                        ),
                        ft.Container(height=SPACE_MD),
                        text_body_medium(
                            "See where you stand, find a peer who is "
                            "strong in your weakest skill, and learn "
                            "together.",
                            color=TEXT_ON_DARK_DIM,
                        ),
                        ft.Container(height=SPACE_LG),
                        # wrap: the two pills together are wider than a
                        # phone-width hero, so the second stacks below
                        # instead of spilling out of the card.
                        ft.Row(
                            controls=[
                                accent_button(
                                    "Find a peer",
                                    icon=ft.Icons.SEARCH,
                                    on_click=lambda e: switch_to(page, 1),
                                ),
                                outline_button,
                            ],
                            spacing=SPACE_MD,
                            wrap=True,
                            run_spacing=SPACE_MD,
                        ),
                    ],
                    spacing=SPACE_XS,
                    expand=True,
                ),
                hero_code,
            ],
            spacing=SPACE_LG,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        padding=SPACE_XL,
    )

    # ---- Stat cards ----------------------------------------------------
    stat_row = ft.ResponsiveRow(
        controls=[
            stat_card(
                "Registered peers",
                user_count,
                ft.Icons.GROUP,
                BLUE_50,
                BLUE_800,
                caption="live from your local workspace",
                col={"xs": 12, "md": 4},
            ),
            stat_card(
                "Skills tracked",
                skill_count,
                ft.Icons.PSYCHOLOGY,
                BLUE_50,
                BLUE_600,
                caption="live from your local workspace",
                col={"xs": 12, "md": 4},
            ),
            stat_card(
                "Assessments logged",
                len(all_assessments),
                ft.Icons.ASSESSMENT,
                BLUE_50,
                BLUE_600,
                caption="live from your local workspace",
                col={"xs": 12, "md": 4},
            ),
        ],
        spacing=SPACE_MD,
        run_spacing=SPACE_MD,
    )

    # ---- Your skill gaps -----------------------------------------------
    if top_gaps:
        gap_controls = []
        for assessment in top_gaps:
            skill_name = (
                assessment.get("skill_name")
                or assessment.get("skill")
                or "Skill"
            )
            score = int(assessment.get("score", 0) or 0)
            gap_controls.append(
                ft.Row(
                    controls=[
                        ft.Text(
                            skill_name,
                            size=14,
                            weight=ft.FontWeight.W_600,
                            color=_ds.TEXT_PRIMARY,
                            width=110,
                        ),
                        score_bar(score),
                        score_badge(score),
                    ],
                    spacing=SPACE_MD,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                )
            )
        gaps_body = ft.Column(controls=gap_controls, spacing=SPACE_MD)
    else:
        gaps_body = text_body_medium(
            "No assessments yet - record one to see your skill gaps.",
            color=_ds.TEXT_TERTIARY,
        )

    gaps_card = card(
        content=ft.Column(
            controls=[
                section_title(
                    "01",
                    "Your skill gaps",
                    subtitle="Lowest scores first - start here",
                ),
                ft.Container(height=SPACE_MD),
                gaps_body,
            ],
            spacing=SPACE_XS,
        ),
        padding=SPACE_LG,
        col={"xs": 12, "lg": 6},
    )

    # ---- How pairing works ---------------------------------------------
    def step_row(number, title, description, icon, bg, fg, target):
        return ft.Container(
            content=ft.Row(
                controls=[
                    icon_box(icon, bg, fg, size=40, icon_size=20),
                    ft.Column(
                        controls=[
                            ft.Row(
                                controls=[
                                    mono(
                                        number,
                                        size=11,
                                        color=fg,
                                        weight=ft.FontWeight.BOLD,
                                    ),
                                    ft.Text(
                                        title,
                                        size=15,
                                        weight=ft.FontWeight.W_600,
                                        color=_ds.TEXT_PRIMARY,
                                    ),
                                ],
                                spacing=SPACE_SM,
                                vertical_alignment=(
                                    ft.CrossAxisAlignment.CENTER
                                ),
                            ),
                            ft.Text(
                                description,
                                size=13,
                                color=_ds.TEXT_TERTIARY,
                            ),
                        ],
                        spacing=SPACE_XS,
                        expand=True,
                    ),
                    ft.Icon(
                        ft.Icons.CHEVRON_RIGHT,
                        size=20,
                        color=_ds.TEXT_TERTIARY,
                    ),
                ],
                spacing=SPACE_MD,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            bgcolor=_ds.CANVAS,
            border=ft.Border.all(1, _ds.BORDER_SUBTLE),
            border_radius=RADIUS_MD,
            padding=SPACE_MD,
            on_click=lambda e, idx=target: switch_to(page, idx),
            ink=True,
        )

    steps_card_inner = ft.Column(
        controls=[
            section_title(
                "02",
                "How pairing works",
                subtitle="Three taps from gap to pair session",
            ),
            ft.Container(height=SPACE_MD),
            step_row(
                "01",
                "Assess yourself",
                "Score your skills honestly - your gaps surface here.",
                ft.Icons.ASSESSMENT,
                BLUE_50,
                BLUE_800,
                3,
            ),
            step_row(
                "02",
                "Match at 80+",
                "We suggest peers scoring 80+ in your weakest skill.",
                ft.Icons.SEARCH,
                BLUE_50,
                BLUE_600,
                1,
            ),
            step_row(
                "03",
                "Accept & learn together",
                "Send a request, get accepted, and pair up.",
                ft.Icons.HANDSHAKE,
                BLUE_50,
                BLUE_600,
                2,
            ),
        ],
        spacing=SPACE_MD,
    )

    pairing_card = card(
        content=steps_card_inner,
        padding=SPACE_LG,
        col={"xs": 12, "lg": 6},
    )

    two_column = ft.ResponsiveRow(
        controls=[gaps_card, pairing_card],
        spacing=SPACE_MD,
        run_spacing=SPACE_MD,
    )

    # ---- Assemble ------------------------------------------------------
    content = ft.Column(
        controls=[hero, stat_row, two_column],
        spacing=SPACE_LG,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )

    observe_shared_data(page, "dashboard")
    return page_layout(content, padding=SPACE_XL, page=page)

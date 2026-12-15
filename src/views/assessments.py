"""Assessments view for managing and viewing skill assessment scores."""

import flet as ft

from utils import design_system as _ds
from utils.design_system import (
    BLUE_50,
    BLUE_200,
    BLUE_400,
    BLUE_600,
    BLUE_800,
    SPACE_LG,
    SPACE_MD,
    SPACE_SM,
    SPACE_XL,
    SPACE_XS,
    TEXT_ON_DARK_DIM,
    WEIGHT_BOLD,
    WEIGHT_SEMIBOLD,
    accent_button,
    avatar,
    busy_state,
    card,
    create_dropdown,
    create_text_field,
    dark_panel,
    divider,
    empty_state,
    get_snackbar_style,
    icon_box,
    loading_indicator,
    mono,
    page_header,
    page_layout,
    score_badge,
    score_bar,
    section_title,
    stat_card,
)
from viewmodels import AssessmentViewModel, SkillsViewModel

try:
    from viewmodels.shared_state import shared_state_for
except ImportError:
    from src.viewmodels.shared_state import shared_state_for

try:
    from services.validation import assessment_score_text
except ImportError:
    from src.services.validation import assessment_score_text


def assessments_view(page: ft.Page) -> ft.Container:
    """Return the Assessments screen: your scores, recorded by you."""
    assessment_vm = AssessmentViewModel(page)
    skills_vm = SkillsViewModel(page)

    # Assessments are always recorded for the signed-in user.
    current_user_id = getattr(page, "current_user_id", None)
    user_data = page.data.get("user", {}) if isinstance(page.data, dict) else {}
    current_user = assessment_vm.users.get(
        current_user_id, user_data if isinstance(user_data, dict) else {}
    )
    current_user_name = current_user.get("display_name", "You")

    # No fixed widths: these fields sit in expand/ResponsiveRow slots
    # that already size them. A fixed 400/300px field is wider than a
    # phone-width card and forced the whole page past the right edge.
    # Search filter
    search_input = create_text_field(
        label="Search by skill name",
        hint_text="Type to filter...",
        prefix_icon=ft.Icons.SEARCH,
    )

    # Form to add a new assessment for the current user
    skill_dropdown = create_dropdown(
        label="Skill",
        hint_text="Select a skill",
        options=[],
        # Fill the ResponsiveRow slot instead of shrinking to the hint
        # text width (a bare Dropdown sizes to its content).
        expand=True,
    )

    score_input = create_text_field(
        label="Score (0-100)",
        hint_text="Enter score",
        prefix_icon=ft.Icons.GRADE,
        keyboard_type=ft.KeyboardType.NUMBER,
    )

    # Score slider + big mono readout, kept in sync with the score field.
    score_readout = mono("0", size=32, color="#FFFFFF", weight=WEIGHT_BOLD)
    score_slider = ft.Slider(
        min=0, max=100, divisions=100, value=0, expand=True,
        active_color=BLUE_400,
        inactive_color="#7593AF55",
        thumb_color="#FFFFFF",
    )

    # Statistics + history containers, rebuilt by the refresh helpers.
    stats_column = ft.Column(controls=[], spacing=SPACE_MD)
    history_column = ft.Column(controls=[], spacing=SPACE_SM)

    def _my_assessments(assessment_vm):
        return [
            a
            for a in assessment_vm.assessments.values()
            if a.get("user_id") == current_user_id
        ]

    def _update_stats(page, assessment_vm, stats_container):
        """Update statistics cards for the current user only."""
        stats_container.controls = []

        my_assessments = _my_assessments(assessment_vm)
        total_assessments = len(my_assessments)

        if my_assessments:
            avg_score = sum(a["score"] for a in my_assessments) / total_assessments
        else:
            avg_score = 0

        skills_assessed = len({a["skill_name"] for a in my_assessments})

        skill_counts = {}
        for a in my_assessments:
            skill = a["skill_name"]
            skill_counts[skill] = skill_counts.get(skill, 0) + 1
        most_common_skill = (
            max(skill_counts, key=skill_counts.get) if skill_counts else "None"
        )

        stats = [
            ("Your Assessments", str(total_assessments), ft.Icons.ASSIGNMENT,
             BLUE_50, BLUE_800, "scores you recorded"),
            ("Your Average", f"{avg_score:.1f}", ft.Icons.TRENDING_UP,
             BLUE_50, BLUE_600, "across your skills"),
            ("Skills Assessed", str(skills_assessed), ft.Icons.PSYCHOLOGY,
             BLUE_200, BLUE_800, "distinct skills"),
            ("Top Skill", most_common_skill, ft.Icons.STAR,
             BLUE_50, BLUE_400, "your most assessed"),
        ]

        stat_cards = []
        for label, value, icon, bg_color, icon_color, caption in stats:
            stat_cards.append(
                stat_card(
                    label, value, icon, bg_color, icon_color,
                    caption=caption, col={"xs": 12, "sm": 6, "md": 3},
                )
            )

        stats_container.controls = [
            ft.ResponsiveRow(
                controls=stat_cards,
                spacing=SPACE_MD,
                run_spacing=SPACE_MD,
            )
        ]

        page.update()

    def _refresh_history(page, assessment_vm, history_list, search_filter=""):
        """Refresh YOUR assessment history, filtered by skill name."""
        filtered = []
        for assessment in _my_assessments(assessment_vm):
            skill_name = assessment["skill_name"]
            if search_filter and search_filter.lower() not in skill_name.lower():
                continue
            filtered.append(assessment)

        if not filtered:
            history_list.controls = [
                empty_state(
                    ft.Icons.ASSIGNMENT_OUTLINED,
                    "No assessments found",
                    "Try a different search or record a new score above.",
                )
            ]
            page.update()
            return

        rows = []
        for index, assessment in enumerate(filtered):
            rows.append(
                ft.Row(
                    controls=[
                        icon_box(ft.Icons.PSYCHOLOGY, BLUE_50, BLUE_800, size=40),
                        ft.Column(
                            controls=[
                                ft.Text(
                                    assessment["skill_name"],
                                    size=14,
                                    weight=WEIGHT_SEMIBOLD,
                                    color=_ds.TEXT_PRIMARY,
                                ),
                                mono(
                                    str(assessment.get("taken_at", "N/A")),
                                    size=11,
                                    color=_ds.TEXT_TERTIARY,
                                ),
                            ],
                            spacing=SPACE_XS,
                            expand=True,
                        ),
                        score_bar(assessment["score"], height=8),
                        score_badge(assessment["score"]),
                    ],
                    spacing=SPACE_MD,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                )
            )
            if index < len(filtered) - 1:
                rows.append(divider())

        history_list.controls = rows
        page.update()

    def _refresh_data(page, assessment_vm, skills_vm, skill_dropdown, search_filter=""):
        """Refresh all data in the assessments view."""
        all_skills = list(skills_vm.skills.keys())
        skill_dropdown.options = [
            ft.dropdown.Option(key=s, text=s) for s in all_skills
        ]

        _update_stats(page, assessment_vm, stats_column)
        _refresh_history(page, assessment_vm, history_column, search_filter)
        page.update()

    def on_search_change(e):
        _refresh_data(
            page, assessment_vm, skills_vm, skill_dropdown, e.control.value or ""
        )

    search_input.on_change = on_search_change

    def _on_slider_change(e):
        value = int(e.control.value or 0)
        score_input.value = str(value)
        score_readout.value = str(value)
        page.update()

    def _on_score_change(e):
        try:
            value = assessment_score_text(e.control.value or "")
        except ValueError:
            # Do not clamp invalid text through the slider. Updating the slider
            # here can emit a second change event and replace the user's raw
            # input (for example 101) with 100 before Save is clicked.
            score_readout.value = (e.control.value or "").strip() or "0"
            page.update()
            return
        score_slider.value = value
        score_readout.value = str(value)
        page.update()

    score_slider.on_change = _on_slider_change
    score_input.on_change = _on_score_change

    def on_add_assessment(e):
        skill_name = skill_dropdown.value
        score_text = (score_input.value or "").strip()

        if not skill_name or not score_text:
            snack = get_snackbar_style("Please select a skill and enter a score")
            page.show_dialog(snack)
            page.update()
            return

        try:
            score = assessment_score_text(score_text)
        except ValueError:
            snack = get_snackbar_style("Score must be a number between 0 and 100")
            page.show_dialog(snack)
            page.update()
            return

        try:
            with busy_state(page, add_assessment_btn, assessment_busy):
                result = assessment_vm.create_assessment(
                    current_user_id,
                    skill_name,
                    score,
                )
        except PermissionError:
            snack = get_snackbar_style(
                "You don't have permission to save this assessment."
            )
            page.show_dialog(snack)
            page.update()
            return
        except ValueError as exc:
            snack = get_snackbar_style(f"Error: {exc}")
            page.show_dialog(snack)
            page.update()
            return

        if result >= 0:
            snack = get_snackbar_style(f"Assessment saved for {skill_name}: {score}")
            page.show_dialog(snack)
            score_input.value = ""
            score_slider.value = 0
            score_readout.value = "0"
            _refresh_data(page, assessment_vm, skills_vm, skill_dropdown)
            shared_state_for(page).publish("assessments_changed")
            page.update()
        else:
            snack = get_snackbar_style("Error: Could not save assessment")
            page.show_dialog(snack)
            page.update()

    add_assessment_btn = accent_button(
        "Save assessment",
        icon=ft.Icons.SAVE,
        on_click=on_add_assessment,
        width=220,
        height=50,
    )
    assessment_busy = ft.Row(
        controls=[
            loading_indicator(size=18, color=BLUE_50),
            ft.Text("Saving...", size=12, color=TEXT_ON_DARK_DIM),
        ],
        visible=False,
        spacing=SPACE_SM,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )

    # Initial data load
    _refresh_data(page, assessment_vm, skills_vm, skill_dropdown)

    def refresh_from_shared_state(_event):
        assessment_vm._load_all()
        skills_vm.skills = {
            name: None for name in skills_vm.get_skills()
        }
        _refresh_data(
            page,
            assessment_vm,
            skills_vm,
            skill_dropdown,
            search_input.value or "",
        )


    # Form panel — deep ink, with the slider + readout under the fields.
    form_panel = dark_panel(
        ft.Column(
            controls=[
                section_title(
                    "01",
                    "Record a score",
                    "Score yourself honestly — your gaps drive peer matching.",
                    dark=True,
                ),
                ft.Container(height=SPACE_MD),
                ft.Row(
                    controls=[
                        avatar(current_user_name, size=36),
                        ft.Column(
                            controls=[
                                mono(
                                    "RECORDING FOR",
                                    size=10,
                                    color=TEXT_ON_DARK_DIM,
                                    weight=WEIGHT_BOLD,
                                ),
                                ft.Text(
                                    current_user_name,
                                    size=14,
                                    weight=WEIGHT_SEMIBOLD,
                                    color="#FFFFFF",
                                ),
                            ],
                            spacing=2,
                        ),
                    ],
                    spacing=SPACE_MD,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                ft.Container(height=SPACE_LG),
                ft.ResponsiveRow(
                    controls=[
                        ft.Container(content=skill_dropdown, col={"xs": 12, "md": 6}),
                        ft.Container(content=score_input, col={"xs": 12, "md": 6}),
                    ],
                    spacing=SPACE_MD,
                    run_spacing=SPACE_MD,
                ),
                ft.Container(height=SPACE_MD),
                ft.Column(
                    controls=[
                        ft.Row(
                            controls=[
                                mono(
                                    "SCORE SLIDER",
                                    size=11,
                                    color=TEXT_ON_DARK_DIM,
                                    weight=WEIGHT_BOLD,
                                ),
                                ft.Container(expand=True),
                                score_readout,
                                mono("/100", size=12, color=TEXT_ON_DARK_DIM),
                            ],
                            spacing=SPACE_SM,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                        score_slider,
                    ],
                    spacing=SPACE_XS,
                ),
                ft.Container(height=SPACE_MD),
                ft.Row(
                    controls=[
                        ft.Container(expand=True),
                        assessment_busy,
                        add_assessment_btn,
                    ],
                    spacing=SPACE_SM,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
            ],
            spacing=SPACE_XS,
        )
    )

    # Overview: search field over the live stat cards.
    overview_section = ft.Column(
        controls=[
            section_title(
                "02",
                "Your overview",
                "Your totals across every skill you have assessed.",
            ),
            ft.Row(
                controls=[ft.Container(content=search_input, expand=True)],
            ),
            stats_column,
        ],
        spacing=SPACE_MD,
    )

    # History: custom rows inside a paper card.
    history_card = card(
        ft.Column(
            controls=[
                section_title(
                    "03",
                    "Your assessment history",
                    "Every score you have recorded, newest first.",
                ),
                divider(),
                history_column,
            ],
            spacing=SPACE_MD,
        )
    )

    content = ft.Column(
        controls=[
            page_header(
                "Skill Assessments",
                subtitle="Record and review your own scores — they drive your matches.",
                eyebrow_text="// assessments",
            ),
            form_panel,
            overview_section,
            history_card,
        ],
        spacing=SPACE_XL,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )

    shared_state_for(page).subscribe("assessments", refresh_from_shared_state)
    return page_layout(content, padding=SPACE_XL, page=page)

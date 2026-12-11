"""Assessments view for managing and viewing skill assessment scores."""

import sqlite3

import flet as ft

from viewmodels import AssessmentViewModel, SkillsViewModel


def assessments_view(page: ft.Page) -> ft.Column:
    """Return the Assessments screen."""
    assessment_vm = AssessmentViewModel(page)
    skills_vm = SkillsViewModel(page)

    MIN_SCORE = 80

    # ------------------- Session-based user identification -------------------
    # Assessments now belong to the signed-in user stored in page.data instead
    # of a manual "User" dropdown (raw data-entry form).
    user_data = {}
    if isinstance(getattr(page, "data", None), dict):
        user_data = page.data.get("user", {}) or {}
    user_id = user_data.get("id")
    display_name = user_data.get("display_name", "Unknown")
    email = user_data.get("email", "")

    def _toast(message: str):
        def _show(e=None):
            bar = ft.SnackBar(content=ft.Text(message), action="OK")
            try:
                page.show_dialog(bar)
            except (AttributeError, TypeError):
                page.snack_bar = bar
                bar.open = True
                page.update()

        return _show

    # ------------------- Record / Update Assessment form -------------------
    # Skill: type-to-filter autocomplete combo. Typing narrows the dropdown to
    # skills starting with what you typed (prefix match); you can also type a
    # brand-new skill that isn't in the list yet.
    all_skill_names: list[str] = []

    def _refresh_skill_names():
        nonlocal all_skill_names
        try:
            names = skills_vm.get_skills()
        except sqlite3.Error:
            names = list((getattr(skills_vm, "skills", {}) or {}).keys())
        all_skill_names = sorted(set(names or []))

    def _filter_skills(e):
        prefix = (e.control.value or "").strip().lower()
        if not prefix:
            skill_dropdown.options = [
                ft.dropdown.Option(key=s, text=s) for s in all_skill_names
            ]
            skill_dropdown.visible = False
        else:
            matches = [s for s in all_skill_names if s.lower().startswith(prefix)]
            skill_dropdown.options = [
                ft.dropdown.Option(key=s, text=s) for s in matches
            ]
            skill_dropdown.visible = bool(matches)
        page.update()

    def _pick_skill(e):
        if skill_dropdown.value:
            skill_field.value = skill_dropdown.value
            skill_dropdown.visible = False
            page.update()

    skill_field = ft.TextField(
        label="Skill",
        hint_text="Type or pick a skill",
        width=300,
        on_change=_filter_skills,
    )

    skill_dropdown = ft.Dropdown(
        width=300,
        visible=False,
    )
    skill_dropdown.on_change = _pick_skill

    score_input = ft.TextField(
        label="Score (0-100)",
        value="",
        width=300,
        keyboard_type=ft.KeyboardType.NUMBER,
        hint_text="80+ qualifies as mentor",
    )

    score_helper_text = ft.Text("", visible=False)

    def _validate_score(e):
        raw = e.control.value or ""
        if not raw.strip():
            score_helper_text.visible = False
            page.update()
            return
        try:
            val = int(raw)
        except ValueError:
            score_helper_text.value = "Enter a whole number from 0 to 100."
            score_helper_text.color = ft.Colors.RED_600
            score_helper_text.visible = True
        else:
            if val < 0 or val > 100:
                score_helper_text.value = "Score must be between 0 and 100."
                score_helper_text.color = ft.Colors.RED_600
                score_helper_text.visible = True
            elif val >= MIN_SCORE:
                score_helper_text.value = "Mentor-qualified (80+) for this skill."
                score_helper_text.color = ft.Colors.GREEN_700
                score_helper_text.visible = True
            else:
                score_helper_text.value = (
                    "Below 80 — keep practicing to qualify as a mentor."
                )
                score_helper_text.color = ft.Colors.ORANGE_700
                score_helper_text.visible = True
        page.update()

    score_input.on_change = _validate_score

    # Statistics section
    stats_column = ft.Column(controls=[], spacing=12)

    # Assessment table (Flet 0.86.5-safe kwargs only; full-width parent stretches it)
    assessment_table = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("User")),
            ft.DataColumn(ft.Text("Skill")),
            ft.DataColumn(ft.Text("Score")),
            ft.DataColumn(ft.Text("Taken At")),
        ],
        rows=[],
    )

    def _empty_state(has_history: bool):
        if has_history:
            return ft.Container(
                content=ft.Column(
                    controls=[
                        ft.Icon(
                            ft.Icons.SEARCH_OFF, size=40, color=ft.Colors.GREY_400
                        ),
                        ft.Text("No matches", size=16, weight=ft.FontWeight.BOLD),
                        ft.Text(
                            "No assessments match this search. Try another skill name.",
                            color=ft.Colors.GREY_600,
                        ),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=8,
                ),
                alignment=ft.Alignment(0, 0),
                padding=40,
                expand=True,
            )
        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Icon(
                        ft.Icons.ASSESSMENT_OUTLINED,
                        size=48,
                        color=ft.Colors.GREY_400,
                    ),
                    ft.Text("No assessments yet", size=16, weight=ft.FontWeight.BOLD),
                    ft.Text(
                        "Record your first skill assessment above to see your history here.",
                        color=ft.Colors.GREY_600,
                    ),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=8,
            ),
            alignment=ft.Alignment(0, 0),
            padding=40,
            expand=True,
        )

    # Container whose content swaps between the table and the empty state.
    history_content = ft.Column(
        controls=[_empty_state(False)],
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )

    # Search filter (History section only)
    search_input = ft.TextField(
        label="Search by skill name",
        width=400,
        on_change=lambda e: _refresh_assessment_table(),
    )

    def _filtered_assessments():
        rows = getattr(assessment_vm, "assessments", {}) or {}
        items = list(rows.values()) if isinstance(rows, dict) else list(rows)
        term = (search_input.value or "").strip().lower()
        if term:
            items = [
                a for a in items if term in str(a.get("skill_name", "")).lower()
            ]
        return items

    def _update_stats():
        """Update statistics cards from the current assessments."""
        stats_column.controls = []
        all_assessments = assessment_vm.assessments or {}
        items = (
            list(all_assessments.values())
            if isinstance(all_assessments, dict)
            else list(all_assessments)
        )
        total = len(items)
        avg_score = (sum(a["score"] for a in items) / total) if total else 0
        users_with_assessments = len({a.get("user_id") for a in items})
        skill_counts = {}
        for a in items:
            skill = a.get("skill_name", "Unknown")
            skill_counts[skill] = skill_counts.get(skill, 0) + 1
        most_common = max(skill_counts, key=skill_counts.get) if skill_counts else "None"
        stats = [
            ("Total Assessments", str(total)),
            ("Average Score", f"{avg_score:.1f}"),
            ("Users with Assessments", str(users_with_assessments)),
            ("Most Common Skill", most_common),
        ]
        for label, value in stats:
            stats_column.controls.append(
                ft.Row(
                    controls=[
                        ft.Container(content=ft.Text(label, size=14), expand=True),
                        ft.Container(
                            content=ft.Text(value, size=14, weight=ft.FontWeight.BOLD),
                            expand=True,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                )
            )

    def _refresh_assessment_table():
        assessment_table.rows = []
        for a in _filtered_assessments():
            user = (getattr(assessment_vm, "users", {}) or {}).get(a.get("user_id"), {})
            name = user.get("display_name") if isinstance(user, dict) else None
            if not name and a.get("user_id") == user_id:
                name = display_name
            assessment_table.rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(name or "Unknown")),
                        ft.DataCell(ft.Text(str(a.get("skill_name", "")))),
                        ft.DataCell(ft.Text(str(a.get("score", "")))),
                        ft.DataCell(ft.Text(str(a.get("taken_at", "N/A")))),
                    ],
                )
            )
        has_any = bool(getattr(assessment_vm, "assessments", None))
        history_content.controls = (
            [assessment_table]
            if assessment_table.rows
            else [_empty_state(has_any)]
        )

    def _refresh_data():
        """Refresh skill options, stats, and table."""
        _refresh_skill_names()
        _update_stats()
        _refresh_assessment_table()
        page.update()

    def on_add_assessment(e):
        skill_name = skill_field.value
        score_text = (score_input.value or "").strip()

        if not skill_name:
            _toast("Please select a skill")()
            return
        if not score_text:
            _toast("Please enter a score")()
            return
        try:
            score = int(score_text)
            if score < 0 or score > 100:
                raise ValueError("Score must be between 0 and 100")
        except ValueError:
            _toast("Score must be a number between 0 and 100")()
            return
        if not user_id:
            _toast("No signed-in user. Please sign in first.")()
            return

        try:
            result = assessment_vm.create_assessment(int(user_id), skill_name, score)
        except sqlite3.Error:
            _toast("Error: Could not save assessment")()
            return

        if result is not None and result >= 0:
            if score >= MIN_SCORE:
                msg = f"Saved {skill_name}: {score} — you qualify as a mentor (80+)!"
            else:
                msg = f"Saved {skill_name}: {score}."
            _toast(msg)()
            score_input.value = ""
            score_helper_text.visible = False
            _refresh_data()
        else:
            _toast("Error: Could not save assessment")()

    add_assessment_btn = ft.ElevatedButton(
        "Add Assessment", on_click=on_add_assessment, width=200
    )

    # ------------------- Session banners -------------------
    if not user_id:
        session_box = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Icon(
                                ft.Icons.WARNING, color=ft.Colors.AMBER_700, size=20
                            ),
                            ft.Text(
                                "No signed-in user",
                                size=14,
                                weight=ft.FontWeight.BOLD,
                                color=ft.Colors.AMBER_700,
                            ),
                        ],
                        spacing=8,
                    ),
                    ft.Text(
                        "Please sign in before recording assessments.",
                        color=ft.Colors.AMBER_700,
                        size=13,
                    ),
                ],
                spacing=4,
            ),
            bgcolor=ft.Colors.AMBER_50,
            border_radius=8,
            padding=12,
        )
    elif display_name == "Unknown" and not email:
        session_box = ft.Container(height=0)
    else:
        session_box = ft.Container(
            content=ft.Row(
                controls=[
                    ft.Icon(ft.Icons.PERSON, size=16, color=ft.Colors.BLUE_600),
                    ft.Text(display_name, weight=ft.FontWeight.BOLD),
                    ft.Text(f" ({email})", color=ft.Colors.GREY_600, size=12),
                ],
                spacing=4,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            bgcolor=ft.Colors.BLUE_50,
            border_radius=8,
            padding=12,
        )

    # Initial data load
    _refresh_data()

    return ft.Column(
        controls=[
            ft.Text("Skill Assessments", size=24, weight=ft.FontWeight.BOLD),
            ft.Divider(height=24),
            # Record / Update Assessment section (separate from search/history)
            ft.Text("Record / Update Assessment", size=20, weight=ft.FontWeight.BOLD),
            session_box,
            ft.Row(
                controls=[
                    ft.Column(
                        controls=[skill_field, skill_dropdown],
                        spacing=8,
                        horizontal_alignment=ft.CrossAxisAlignment.START,
                    ),
                    score_input,
                    add_assessment_btn,
                ],
                spacing=12,
                wrap=True,
            ),
            score_helper_text,
            ft.Divider(height=24),
            # Statistics section — full width
            ft.Text("Statistics", size=20, weight=ft.FontWeight.BOLD),
            ft.Container(
                content=stats_column,
                bgcolor=ft.Colors.GREY_50,
                border_radius=8,
                padding=16,
                expand=True,
            ),
            ft.Divider(height=24),
            # Assessment History section — search lives here, table stretches full width
            ft.Text("Assessment History", size=20, weight=ft.FontWeight.BOLD),
            ft.Container(content=search_input, expand=True),
            ft.Container(
                content=history_content,
                bgcolor=ft.Colors.GREY_50,
                border_radius=8,
                padding=16,
                expand=True,
            ),
        ],
        expand=True,
        scroll=ft.ScrollMode.AUTO,
    )

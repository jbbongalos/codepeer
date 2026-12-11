"""Assessments view for managing and viewing skill assessment scores."""

import flet as ft

from viewmodels import AssessmentViewModel, SkillsViewModel, UsersViewModel


def assessments_view(page: ft.Page) -> ft.Column:
    """Return the Assessments screen."""
    assessment_vm = AssessmentViewModel(page)
    skills_vm = SkillsViewModel(page)
    users_vm = UsersViewModel(page)

    # Search filter
    search_input = ft.TextField(
        label="Search by skill name",
        width=400,
    )

    # Form to add new assessment
    user_dropdown = ft.Dropdown(
        label="User",
        hint_text="Select a user",
        width=300,
        options=[],
    )

    skill_dropdown = ft.Dropdown(
        label="Skill",
        hint_text="Select a skill",
        width=300,
        options=[],
    )

    score_input = ft.TextField(
        label="Score (0-100)",
        value="",
        width=300,
        keyboard_type=ft.KeyboardType.NUMBER,
    )

    # Statistics section
    stats_column = ft.Column(
        controls=[],
        spacing=12,
    )

    # Assessment table
    assessment_table = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("User")),
            ft.DataColumn(ft.Text("Skill")),
            ft.DataColumn(ft.Text("Score")),
            ft.DataColumn(ft.Text("Taken At")),
        ],
        rows=[],
    )

    def _update_stats(page, assessment_vm, stats_column):
        """Update statistics cards."""
        stats_column.controls = []

        all_assessments = assessment_vm.assessments
        total_assessments = len(all_assessments)

        if all_assessments:
            avg_score = sum(a["score"] for a in all_assessments.values()) / total_assessments
        else:
            avg_score = 0

        users_with_assessments = len({a["user_id"] for a in all_assessments.values()})

        skill_counts = {}
        for a in all_assessments.values():
            skill = a["skill_name"]
            skill_counts[skill] = skill_counts.get(skill, 0) + 1
        most_common_skill = max(skill_counts, key=skill_counts.get) if skill_counts else "None"

        stats = [
            ("Total Assessments", str(total_assessments)),
            ("Average Score", f"{avg_score:.1f}"),
            ("Users with Assessments", str(users_with_assessments)),
            ("Most Common Skill", most_common_skill),
        ]

        for label, value in stats:
            stats_column.controls.append(
                ft.Row(
                    controls=[
                        ft.Container(content=ft.Text(label, size=14, width=200), expand=True),
                        ft.Container(content=ft.Text(value, size=14, weight=ft.FontWeight.BOLD), expand=True),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                )
            )

        page.update()

    def _refresh_assessment_table(page, assessment_vm, table):
        """Refresh the assessment data table."""
        all_assessments = assessment_vm.assessments
        table.rows = []
        for assessment in all_assessments.values():
            user = assessment_vm.users.get(assessment["user_id"], {})
            table.rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(user.get("display_name", "Unknown"))),
                        ft.DataCell(ft.Text(assessment["skill_name"])),
                        ft.DataCell(ft.Text(str(assessment["score"]))),
                        ft.DataCell(ft.Text(assessment.get("taken_at", "N/A"))),
                    ],
                )
            )
        page.update()

    def _refresh_data(page, assessment_vm, skills_vm, users_vm, user_dropdown, skill_dropdown):
        """Refresh all data in the assessments view."""
        all_users = list(assessment_vm.users.values())
        user_dropdown.options = [
            ft.dropdown.Option(key=f"u_{u['id']}", text=f"{u['display_name']} ({u['email']})")
            for u in all_users
        ]

        all_skills = list(skills_vm.skills.keys())
        skill_dropdown.options = [
            ft.dropdown.Option(key=s, text=s) for s in all_skills
        ]

        _update_stats(page, assessment_vm, stats_column)
        _refresh_assessment_table(page, assessment_vm, assessment_table)
        page.update()

    def on_add_assessment(e):
        user_id = user_dropdown.value
        skill_name = skill_dropdown.value
        score_text = score_input.value.strip()

        if not user_id or not skill_name or not score_text:
            page.snack_bar = ft.SnackBar(
                content=ft.Text("Please fill in all fields"),
                action="OK",
            )
            page.snack_bar.open = True
            page.update()
            return

        try:
            score = int(score_text)
            if score < 0 or score > 100:
                raise ValueError("Score must be between 0 and 100")
        except ValueError:
            page.snack_bar = ft.SnackBar(
                content=ft.Text("Score must be a number between 0 and 100"),
                action="OK",
            )
            page.snack_bar.open = True
            page.update()
            return

        result = assessment_vm.create_assessment(
            int(user_id.split("_")[1]) if "_" in user_id else int(user_id),
            skill_name,
            score,
        )

        if result >= 0:
            page.snack_bar = ft.SnackBar(
                content=ft.Text(f"New assessment saved for {skill_name}: {score}"),
                action="OK",
            )
            page.snack_bar.open = True
            score_input.value = ""
            _refresh_data(page, assessment_vm, skills_vm, users_vm, user_dropdown, skill_dropdown)
            page.update()
        else:
            page.snack_bar = ft.SnackBar(
                content=ft.Text("Error: Could not save assessment"),
                action="OK",
            )
            page.snack_bar.open = True
            page.update()

    add_assessment_btn = ft.ElevatedButton("Add Assessment", on_click=on_add_assessment, width=200)

    # Initial data load
    _refresh_data(page, assessment_vm, skills_vm, users_vm, user_dropdown, skill_dropdown)

    return ft.Column(
        controls=[
            ft.Text("Skill Assessments", size=24, weight=ft.FontWeight.BOLD),
            ft.Divider(height=24),
            # Search and form
            ft.Row(
                controls=[
                    search_input,
                    user_dropdown,
                    skill_dropdown,
                    score_input,
                    add_assessment_btn,
                ],
                spacing=12,
                wrap=True,
            ),
            ft.Divider(height=24),
            # Statistics
            ft.Text("Statistics", size=20, weight=ft.FontWeight.BOLD),
            ft.Container(
                content=stats_column,
                bgcolor=ft.Colors.GREY_50,
                border_radius=8,
                padding=16,
                expand=True,
            ),
            ft.Divider(height=24),
            # Assessment table
            ft.Text("Assessment History", size=20, weight=ft.FontWeight.BOLD),
            ft.Container(
                content=ft.Column(
                    controls=[assessment_table],
                    scroll=ft.ScrollMode.AUTO,
                    expand=True,
                ),
                bgcolor=ft.Colors.GREY_50,
                border_radius=8,
                padding=16,
                expand=True,
            ),
        ],
        expand=True,
        scroll=ft.ScrollMode.AUTO,
    )

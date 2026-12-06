"""Skills view for adding skills and viewing assessment scores."""

import flet as ft

from viewmodels import AssessmentViewModel, SkillsViewModel


def skills_view(page: ft.Page) -> ft.Column:
    """Return the Skills screen with form and score table."""
    assessment_vm = AssessmentViewModel(page)
    skills_vm = SkillsViewModel(page)

    # Form section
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

    # Form submit handler
    def on_submit(e):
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

        # Create assessment
        result = assessment_vm.create_assessment(
            int(user_id.split("_")[1]) if "_" in user_id else int(user_id),
            skill_name,
            score,
        )

        if result >= 0:
            page.snack_bar = ft.SnackBar(
                content=ft.Text(f"Assessment saved for {skill_name}: {score}"),
                action="OK",
            )
            page.snack_bar.open = True
            score_input.value = ""
            _refresh_skills_view(
                page, assessment_vm, skills_vm, user_dropdown, skill_dropdown
            )
            page.update()
        else:
            page.snack_bar = ft.SnackBar(
                content=ft.Text("Error: Skill not found. Please add the skill first."),
                action="OK",
            )
            page.snack_bar.open = True
            page.update()

    submit_btn = ft.ElevatedButton("Save Assessment", on_click=on_submit, width=200)

    # Assessment table section
    assessment_rows = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("User")),
            ft.DataColumn(ft.Text("Skill")),
            ft.DataColumn(ft.Text("Score")),
            ft.DataColumn(ft.Text("Last Taken")),
        ],
        rows=[],
    )

    def _refresh_skills_view(
        page, assessment_vm, skills_vm, user_dropdown, skill_dropdown
    ):
        """Refresh all data in the skills view."""
        # Refresh user dropdown
        all_users = list(assessment_vm.users.values())
        user_dropdown.options = [
            ft.dropdown.Option(
                key=f"u_{u['id']}", text=f"{u['display_name']} ({u['email']})"
            )
            for u in all_users
        ]

        # Refresh skills table
        all_assessments = assessment_vm.assessments
        assessment_rows.rows = []
        for assessment in all_assessments.values():
            user = assessment_vm.users.get(assessment["user_id"], {})
            assessment_rows.rows.append(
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

    # Initial data load
    _refresh_skills_view(page, assessment_vm, skills_vm, user_dropdown, skill_dropdown)

    # Buttons
    add_user_btn = ft.OutlinedButton(
        "Add User",
        icon=ft.Icons.PERSON_ADD,
        on_click=lambda e: _add_user_dialog(page),
        width=150,
    )

    add_skill_btn = ft.OutlinedButton(
        "Add Skill",
        icon=ft.Icons.ADD_BOX,
        on_click=lambda e: _add_skill_dialog(page),
        width=150,
    )

    return ft.Column(
        controls=[
            ft.Text("Skills & Assessments", size=24, weight=ft.FontWeight.BOLD),
            ft.Divider(height=24),
            # Form section
            ft.Text("Add New Assessment", size=20, weight=ft.FontWeight.BOLD),
            ft.Row(
                controls=[
                    user_dropdown,
                    skill_dropdown,
                    score_input,
                    submit_btn,
                ],
                spacing=12,
                wrap=True,
            ),
            ft.Divider(height=24),
            # Actions
            ft.Row(
                controls=[
                    add_user_btn,
                    add_skill_btn,
                ],
                spacing=12,
            ),
            ft.Divider(height=24),
            # Assessment table
            ft.Text("Assessment History", size=20, weight=ft.FontWeight.BOLD),
            ft.Container(
                content=ft.Column(
                    controls=[assessment_rows],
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


def _add_user_dialog(page: ft.Page):
    """Show a dialog to add a new user."""
    name_input = ft.TextField(label="Display Name", width=300)
    email_input = ft.TextField(
        label="Email", width=300, keyboard_type=ft.KeyboardType.EMAIL_ADDRESS
    )

    def save_user(e):
        # In a real app, this would save to the database
        page.snack_bar = ft.SnackBar(
            content=ft.Text(f"User '{name_input.value}' added"),
            action="OK",
        )
        page.snack_bar.open = True
        page.close_dialog()
        page.update()

    page.open(
        ft.AlertDialog(
            title=ft.Text("Add New User"),
            content=ft.Column(
                controls=[name_input, email_input],
                width=400,
            ),
            actions=[
                ft.TextButton("Cancel", on_click=lambda e: page.close_dialog()),
                ft.TextButton("Save", on_click=save_user),
            ],
        )
    )


def _add_skill_dialog(page: ft.Page):
    """Show a dialog to add a new skill."""
    skill_input = ft.TextField(label="Skill Name", width=300)

    def save_skill(e):
        skill_name = skill_input.value.strip()
        if not skill_name:
            page.snack_bar = ft.SnackBar(
                content=ft.Text("Please enter a skill name"),
                action="OK",
            )
            page.snack_bar.open = True
            return
        page.snack_bar = ft.SnackBar(
            content=ft.Text(f"Skill '{skill_name}' added"),
            action="OK",
        )
        page.snack_bar.open = True
        page.close_dialog()
        page.update()

    page.open(
        ft.AlertDialog(
            title=ft.Text("Add New Skill"),
            content=ft.Column(
                controls=[skill_input],
                width=400,
            ),
            actions=[
                ft.TextButton("Cancel", on_click=lambda e: page.close_dialog()),
                ft.TextButton("Save", on_click=save_skill),
            ],
        )
    )

"""Skills view: the skill library, top scorers, and user/skill management."""

import logging
import sqlite3

import flet as ft

from utils import design_system as _ds
from utils.design_system import (
    SPACE_MD,
    SPACE_SM,
    SPACE_XL,
    SPACE_XS,
    WEIGHT_BOLD,
    WEIGHT_SEMIBOLD,
    avatar,
    card,
    clamp_width,
    create_text_field,
    divider,
    eyebrow,
    get_dialog_style,
    get_snackbar_style,
    is_compact,
    mono,
    page_header,
    page_layout,
    primary_button,
    score_badge,
    score_bar,
    score_color,
    secondary_button,
    section_title,
    text_body_small,
)
from viewmodels import AssessmentViewModel, SkillsViewModel

try:
    from viewmodels.shared_state import shared_state_for
except ImportError:
    from src.viewmodels.shared_state import shared_state_for

try:
    from security.rbac import get_permissions
except ImportError:  # Running as src.views.skills (tests / source imports)
    from src.security.rbac import get_permissions

logger = logging.getLogger(__name__)


def _actor_permissions(page) -> frozenset:
    """Return the signed-in actor's current permissions, read from the DB."""
    actor_id = getattr(page, "current_user_id", None)
    if not actor_id:
        return frozenset()
    try:
        from data.db import connect, create_schema

        conn = connect()
        try:
            create_schema(conn)
            return get_permissions(conn, actor_id)
        finally:
            conn.close()
    except (ImportError, sqlite3.Error, OSError):
        try:
            from src.data.db import connect, create_schema

            conn = connect()
            try:
                create_schema(conn)
                return get_permissions(conn, actor_id)
            finally:
                conn.close()
        except (ImportError, sqlite3.Error, OSError):
            return frozenset()


def skills_view(page: ft.Page) -> ft.Container:
    """Return the Skills screen with form, library grid, and recent list."""
    compact = is_compact(page)
    assessment_vm = AssessmentViewModel(page)
    skills_vm = SkillsViewModel(page)

    # Scoring lives on the Assessments page — this page is the library.
    # Skill library grid + recent assessments list, rebuilt on refresh.
    library_column = ft.Column(controls=[], spacing=SPACE_MD)
    recent_column = ft.Column(controls=[], spacing=SPACE_SM)

    def _assessment_row(assessment):
        user = assessment_vm.users.get(assessment["user_id"], {})
        user_name = user.get("display_name", "Unknown")
        return ft.Row(
            controls=[
                avatar(user_name),
                ft.Column(
                    controls=[
                        ft.Text(
                            user_name,
                            size=14,
                            weight=WEIGHT_SEMIBOLD,
                            color=_ds.TEXT_PRIMARY,
                        ),
                        mono(
                            assessment["skill_name"],
                            size=11,
                            color=_ds.TEXT_TERTIARY,
                        ),
                    ],
                    spacing=SPACE_XS,
                    expand=True,
                ),
                score_bar(assessment["score"], height=8),
                score_badge(assessment["score"]),
                # The timestamp is dropped on phones: avatar + name +
                # bar + badge already fill the width.
                *(
                    []
                    if compact
                    else [
                        mono(
                            str(assessment.get("taken_at", "N/A")),
                            size=11,
                            color=_ds.TEXT_TERTIARY,
                        )
                    ]
                ),
            ],
            spacing=SPACE_MD,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

    def _refresh_skills_view(page, assessment_vm, skills_vm):
        """Refresh all data in the skills view."""
        # Reload so rows added through the dialogs show up straight away.
        load_all = getattr(assessment_vm, "_load_all", None)
        if callable(load_all):
            try:
                load_all()
            except Exception as exc:  # noqa: BLE001 — fall back to cached data
                logger.warning("Could not reload data: %s", exc)

        try:
            skill_names = list(skills_vm.get_skills())
        except Exception:  # noqa: BLE001 — fall back to cached skills
            skill_names = list(getattr(skills_vm, "skills", {}) or {})

        # Per-skill aggregates: count, average score, top scorer.
        aggregates = {
            name: {"scores": [], "top_name": None, "top_score": -1}
            for name in skill_names
        }
        for assessment in assessment_vm.assessments.values():
            entry = aggregates.setdefault(
                assessment["skill_name"],
                {"scores": [], "top_name": None, "top_score": -1},
            )
            entry["scores"].append(assessment["score"])
            if assessment["score"] > entry["top_score"]:
                entry["top_score"] = assessment["score"]
                user = assessment_vm.users.get(assessment["user_id"], {})
                entry["top_name"] = user.get("display_name", "Unknown")

        skill_cards = []
        for skill_name, entry in aggregates.items():
            count = len(entry["scores"])
            avg = sum(entry["scores"]) / count if count else 0
            top_name = entry["top_name"] or "None"
            top_score = entry["top_score"] if count else 0
            caption = f"{count} assessments · top: {top_name} ({top_score})"
            skill_cards.append(
                card(
                    ft.Column(
                        controls=[
                            eyebrow(f"// {skill_name}"),
                            ft.Text(
                                skill_name,
                                size=20,
                                weight=WEIGHT_BOLD,
                                color=_ds.TEXT_PRIMARY,
                            ),
                            ft.Text(
                                f"{avg:.1f}",
                                size=36,
                                weight=WEIGHT_BOLD,
                                color=score_color(avg),
                            ),
                            score_bar(avg, height=10),
                            mono(caption, size=11, color=_ds.TEXT_TERTIARY),
                        ],
                        spacing=SPACE_SM,
                    ),
                    col={"xs": 12, "md": 6},
                )
            )

        if skill_cards:
            library_column.controls = [
                ft.ResponsiveRow(
                    controls=skill_cards,
                    spacing=SPACE_MD,
                    run_spacing=SPACE_MD,
                )
            ]
        else:
            library_column.controls = [
                text_body_small("No skills yet. Add a skill using Manage data above.")
            ]

        # Recent assessments: custom rows, newest data as stored.
        assessments = list(assessment_vm.assessments.values())
        if assessments:
            recent_controls = []
            for index, assessment in enumerate(assessments):
                recent_controls.append(_assessment_row(assessment))
                if index < len(assessments) - 1:
                    recent_controls.append(divider())
            recent_column.controls = recent_controls
        else:
            recent_column.controls = [
                text_body_small(
                    "No assessments yet. Record a score in Assessments."
                )
            ]

        page.update()

    # Initial data load
    _refresh_skills_view(page, assessment_vm, skills_vm)
    shared_state_for(page).subscribe(
        "skills",
        lambda event: (
            _refresh_skills_view(page, assessment_vm, skills_vm)
            if event in {
                "assessments_changed",
                "skills_changed",
                "users_changed",
            }
            else None
        ),
    )

    permissions = _actor_permissions(page)
    manage_controls = []

    if "user.create" in permissions:
        manage_controls.append(
            secondary_button(
                "Add User",
                icon=ft.Icons.PERSON_ADD,
                on_click=lambda e: _add_user_dialog(
                    page, assessment_vm, skills_vm, _refresh_skills_view
                ),
                width=160,
                height=44,
            )
        )

    if "skill.create" in permissions:
        manage_controls.append(
            secondary_button(
                "Add Skill",
                icon=ft.Icons.ADD_BOX,
                on_click=lambda e: _add_skill_dialog(
                    page, assessment_vm, skills_vm, _refresh_skills_view
                ),
                width=160,
                height=44,
            )
        )

    library_no = "02" if manage_controls else "01"
    recent_no = "03" if manage_controls else "02"

    manage_card = (
        card(
            ft.Column(
                controls=[
                    section_title(
                        "01",
                        "Manage data",
                        "Add new users or skills to the system.",
                    ),
                    ft.Row(
                        controls=manage_controls,
                        spacing=SPACE_MD,
                        run_spacing=SPACE_MD,
                        wrap=True,
                    ),
                ],
                spacing=SPACE_MD,
            )
        )
        if manage_controls
        else None
    )

    # Skill library grid section
    library_section = ft.Column(
        controls=[
            section_title(
                library_no,
                "Skill library",
                "Average score and top scorer for every skill.",
            ),
            library_column,
        ],
        spacing=SPACE_MD,
    )

    # Recent assessments card
    recent_card = card(
        ft.Column(
            controls=[
                section_title(
                    recent_no,
                    "Recent assessments",
                    "Latest scores across every learner.",
                ),
                divider(),
                recent_column,
            ],
            spacing=SPACE_MD,
        )
    )

    content_controls = [
        page_header(
            "Skills",
            subtitle="Browse the skill library and see who tops each skill.",
            eyebrow_text="// skill library",
        ),
        library_section,
        recent_card,
    ]
    if manage_card is not None:
        content_controls.insert(1, manage_card)

    content = ft.Column(
        controls=content_controls,
        spacing=SPACE_XL,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )

    return page_layout(content, padding=SPACE_XL, page=page)


def _add_user_dialog(page: ft.Page, assessment_vm, skills_vm, refresh_fn):
    """Show a dialog to add a new user."""
    field_width = clamp_width(page, 360)
    name_input = create_text_field(
        label="Display Name",
        hint_text="Enter display name",
        width=field_width,
        prefix_icon=ft.Icons.PERSON,
        autofocus=True,
    )
    email_input = create_text_field(
        label="Email",
        hint_text="you@example.com",
        width=field_width,
        prefix_icon=ft.Icons.EMAIL,
        keyboard_type=ft.KeyboardType.EMAIL,
    )
    password_input = create_text_field(
        label="Password (min 12 chars)",
        hint_text="Enter password",
        width=field_width,
        prefix_icon=ft.Icons.LOCK,
        password=True,
        can_reveal_password=True,
    )

    def save_user(e):
        name = name_input.value.strip() if name_input.value else ""
        email = (
            email_input.value.strip().lower() if email_input.value else ""
        )
        password = password_input.value.strip() if password_input.value else ""

        if not name or not email or not password:
            snack = get_snackbar_style("Please enter name, email, and password")
            page.show_dialog(snack)
            page.update()
            return

        if "@" not in email or "." not in email.split("@")[-1]:
            snack = get_snackbar_style("Please enter a valid email address")
            page.show_dialog(snack)
            page.update()
            return

        if len(password) < 12:
            snack = get_snackbar_style(
                "Password must be at least 12 characters"
            )
            page.show_dialog(snack)
            page.update()
            return

        try:
            try:
                from services.admin_service import create_user
            except ImportError:
                from src.services.admin_service import create_user
            from data.db import connect, create_schema

            conn = connect()
            try:
                create_schema(conn)
                create_user(
                    conn,
                    getattr(page, "current_user_id", None),
                    name,
                    email,
                    password,
                )
            finally:
                conn.close()
            snack = get_snackbar_style(f"User '{name}' added")
            page.show_dialog(snack)
            refresh_fn(page, assessment_vm, skills_vm)
            shared_state_for(page).publish("users_changed")
        except sqlite3.IntegrityError:
            snack = get_snackbar_style(
                "An account with this email already exists"
            )
            page.show_dialog(snack)
        except PermissionError:
            snack = get_snackbar_style(
                "You don't have permission to add users."
            )
            page.show_dialog(snack)
        except (OSError, RuntimeError, ValueError) as exc:
            snack = get_snackbar_style(f"Error: {exc}")
            page.show_dialog(snack)
        page.update()

    dlg = get_dialog_style(
        "Add New User",
        ft.Column(
            controls=[name_input, email_input, password_input],
            spacing=SPACE_MD,
            tight=True,
            width=clamp_width(page, 400),
        ),
        actions=[
            secondary_button(
                "Cancel",
                on_click=lambda e: page.pop_dialog(),
                height=44,
            ),
            primary_button(
                "Save",
                icon=ft.Icons.SAVE,
                on_click=save_user,
                height=44,
            ),
        ],
        width=440,
        page=page,
    )
    page.show_dialog(dlg)


def _add_skill_dialog(page: ft.Page, assessment_vm, skills_vm, refresh_fn):
    """Show a dialog to add a new skill."""
    skill_input = create_text_field(
        label="Skill Name",
        hint_text="e.g., Python, SQL, Git",
        width=clamp_width(page, 360),
        prefix_icon=ft.Icons.PSYCHOLOGY,
        autofocus=True,
    )

    def save_skill(e):
        skill_name = skill_input.value.strip() if skill_input.value else ""
        if not skill_name:
            snack = get_snackbar_style("Please enter a skill name")
            page.show_dialog(snack)
            page.update()
            return
        try:
            try:
                from services.admin_service import (
                    add_skill as gated_add_skill,
                )
            except ImportError:
                from src.services.admin_service import (
                    add_skill as gated_add_skill,
                )
            from data.db import connect, create_schema

            conn = connect()
            try:
                create_schema(conn)
                gated_add_skill(
                    conn,
                    getattr(page, "current_user_id", None),
                    skill_name,
                )
            finally:
                conn.close()
            snack = get_snackbar_style(f"Skill '{skill_name}' added")
            page.show_dialog(snack)
            refresh_fn(page, assessment_vm, skills_vm)
            shared_state_for(page).publish("skills_changed")
        except sqlite3.IntegrityError:
            snack = get_snackbar_style(f"Skill '{skill_name}' already exists")
            page.show_dialog(snack)
        except PermissionError:
            snack = get_snackbar_style(
                "You don't have permission to add skills."
            )
            page.show_dialog(snack)
        except (OSError, RuntimeError, ValueError) as exc:
            snack = get_snackbar_style(f"Error: {exc}")
            page.show_dialog(snack)
        page.update()

    dlg = get_dialog_style(
        "Add New Skill",
        ft.Column(
            controls=[skill_input],
            spacing=SPACE_MD,
            tight=True,
            width=clamp_width(page, 400),
        ),
        actions=[
            secondary_button(
                "Cancel",
                on_click=lambda e: page.pop_dialog(),
                height=44,
            ),
            primary_button(
                "Save",
                icon=ft.Icons.SAVE,
                on_click=save_skill,
                height=44,
            ),
        ],
        width=440,
        page=page,
    )
    page.show_dialog(dlg)

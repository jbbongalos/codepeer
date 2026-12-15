"""Auth view with Sign In and Sign Up toggle."""

import sqlite3

import flet as ft

if __package__ == "src.views":
    from src.data.db import connect
    from src.security.auth import AuthenticationError
    from src.services.auth_service import (
        RegistrationError,
        create_first_admin,
        demo_account_exists,
        has_registered_users,
        login_user,
        register_user,
    )
else:
    from data.db import connect
    from security.auth import AuthenticationError
    from services.auth_service import (
        RegistrationError,
        create_first_admin,
        demo_account_exists,
        has_registered_users,
        login_user,
        register_user,
    )

from utils import design_system as _ds
from utils.design_system import (
    ANIM_FADE_IN,
    BLUE_50,
    BLUE_400,
    BLUE_600,
    BLUE_800,
    CODE_ACCENT,
    CODE_COMMENT,
    CODE_FN,
    CODE_PLAIN,
    CORAL_DARK,
    RADIUS_FULL,
    RADIUS_XL,
    SPACE_2XL,
    SPACE_LG,
    SPACE_MD,
    SPACE_SM,
    SPACE_XL,
    SPACE_XS,
    TEXT_ON_DARK_DIM,
    busy_state,
    code_window,
    create_text_field,
    deep_gradient,
    divider,
    eyebrow,
    get_snackbar_style,
    hard_shadow,
    icon_box,
    loading_indicator,
    logo_mark,
    mono,
    primary_button,
    text_body_medium,
    text_button,
    text_headline_large,
)


def _first_run_admin_view(page, on_success, form_width) -> ft.Column:
    """Create-administrator setup shown only when no account exists yet."""
    name_field = create_text_field(
        label="Display name", hint_text="Administrator name",
        prefix_icon=ft.Icons.PERSON_OUTLINED, width=form_width,
        autofocus=True,
    )
    email_field = create_text_field(
        label="Email address", hint_text="admin@example.com",
        prefix_icon=ft.Icons.EMAIL_OUTLINED, width=form_width,
        keyboard_type=ft.KeyboardType.EMAIL, autocorrect=False,
    )
    password_field = create_text_field(
        label="Password", hint_text="At least 12 characters",
        prefix_icon=ft.Icons.LOCK_OUTLINED, width=form_width,
        password=True, can_reveal_password=True,
    )
    confirm_field = create_text_field(
        label="Confirm Password", hint_text="Repeat your password",
        prefix_icon=ft.Icons.LOCK_OUTLINED, width=form_width,
        password=True, can_reveal_password=True,
        on_submit=lambda e: on_create(e),
    )
    create_button = primary_button(
        "Create administrator", icon=ft.Icons.ADMIN_PANEL_SETTINGS,
        width=form_width, height=50,
    )
    busy_row = ft.Row(
        controls=[loading_indicator(size=18), ft.Text("Creating...", size=12)],
        visible=False, alignment=ft.MainAxisAlignment.CENTER, spacing=SPACE_SM,
        width=form_width, height=50,
    )

    def _error(message):
        page.show_dialog(get_snackbar_style(message, CORAL_DARK))
        page.update()

    def on_create(e):
        name = (name_field.value or "").strip()
        email = (email_field.value or "").strip().lower()
        password = password_field.value or ""
        confirm = confirm_field.value or ""
        if not name or not email or not password:
            _error("Please fill in all fields.")
            return
        if password != confirm:
            _error("Passwords do not match.")
            return
        with busy_state(page, create_button, busy_row):
            conn = connect()
            try:
                try:
                    create_first_admin(conn, name, email, password)
                    user = login_user(conn, email, password)
                except RegistrationError as exc:
                    _error(str(exc))
                    return
                except AuthenticationError as exc:
                    _error(str(exc))
                    return
                except RuntimeError:
                    _error("Unable to initialize account protection. "
                           "Please try again.")
                    return
                except (sqlite3.Error, OSError):
                    _error("Unable to create the administrator right now. "
                           "Please try again.")
                    return
            finally:
                conn.close()
        page.data = {"authenticated": True, "user": user}
        page.current_user_id = user["id"]
        page.show_dialog(
            get_snackbar_style(f"Administrator created for {name}!", BLUE_800)
        )
        on_success()

    create_button.on_click = on_create
    return ft.Column(
        controls=[
            ft.Container(height=SPACE_2XL),
            eyebrow("// first run", color=BLUE_600),
            text_headline_large("Create administrator", color=_ds.TEXT_PRIMARY),
            text_body_medium(
                "No accounts exist yet. Create the administrator account "
                "to set up CodePeer. Regular sign-up afterwards always "
                "creates a student account.",
                color=_ds.TEXT_TERTIARY,
            ),
            ft.Container(height=SPACE_MD),
            name_field,
            email_field,
            password_field,
            confirm_field,
            create_button,
            busy_row,
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=SPACE_MD,
        expand=True,
        scroll=ft.ScrollMode.AUTO,
    )


def auth_view(page: ft.Page, on_success: callable) -> ft.Container:
    """Return the Authentication (Sign In / Sign Up) screen."""

    compact = page.width is not None and page.width < 760
    compact_card_width = (
        max(240, min(312, (page.width or 360) - 2 * SPACE_MD))
        if compact
        else 440
    )
    form_width = (
        compact_card_width - 2 * SPACE_LG - SPACE_MD if compact else 360
    )

    # Keep the sign-in/sign-up screen as the entry point on every install.
    # The one-time administrator setup is available from the sign-up tab
    # while the database is empty; public sign-up remains a student account.
    try:
        _probe = connect()
        try:
            needs_admin = not has_registered_users(_probe)
        finally:
            _probe.close()
    except (sqlite3.Error, OSError, RuntimeError):
        needs_admin = False
    # ---------------- Sign In form ----------------
    si_email = create_text_field(
        label="Email address",
        hint_text="you@example.com",
        prefix_icon=ft.Icons.EMAIL_OUTLINED,
        width=form_width,
        keyboard_type=ft.KeyboardType.EMAIL,
        autocorrect=False,
        autofocus=True,
    )

    si_password = create_text_field(
        label="Password",
        hint_text="Enter your password",
        prefix_icon=ft.Icons.LOCK_OUTLINED,
        width=form_width,
        password=True,
        can_reveal_password=True,
        on_submit=lambda e: on_sign_in(e),
    )

    # ---------------- Sign Up form ----------------
    su_name = create_text_field(
        label="Display name",
        hint_text="How others will see you",
        prefix_icon=ft.Icons.PERSON_OUTLINED,
        width=form_width,
    )

    su_email = create_text_field(
        label="Email address",
        hint_text="you@example.com",
        prefix_icon=ft.Icons.EMAIL_OUTLINED,
        width=form_width,
        keyboard_type=ft.KeyboardType.EMAIL,
        autocorrect=False,
    )

    su_password = create_text_field(
        label="Password",
        hint_text="At least 12 characters",
        prefix_icon=ft.Icons.LOCK_OUTLINED,
        width=form_width,
        password=True,
        can_reveal_password=True,
    )

    su_confirm = create_text_field(
        label="Confirm Password",
        hint_text="Repeat your password",
        prefix_icon=ft.Icons.LOCK_OUTLINED,
        width=form_width,
        password=True,
        can_reveal_password=True,
        on_submit=lambda e: on_sign_up(e),
    )

    su_terms = ft.Checkbox(
        value=False,
        # fill_color is ControlStateValue[ColorValue] in Flet 0.86 — send a
        # proper per-state map instead of a bare string so the Dart client's
        # state-value parser accepts it.
        fill_color={
            ft.ControlState.SELECTED: BLUE_600,
            ft.ControlState.DEFAULT: BLUE_50,
        },
        check_color="#FFFFFF",
    )

    def error(message: str):
        snack = get_snackbar_style(message, CORAL_DARK)
        page.show_dialog(snack)
        page.update()

    def success(message: str):
        snack = get_snackbar_style(message, BLUE_800)
        page.show_dialog(snack)

    def on_sign_in(e):
        email = si_email.value.strip().lower() if si_email.value else ""
        password = si_password.value if si_password.value else ""
        if not email or not password:
            error("Please enter both email and password")
            return

        # Authentication (bcrypt verify, lockout, audit) is the slow
        # part: show progress meanwhile. The backend returns one generic
        # error for unknown email / wrong password / inactive / locked.
        with busy_state(page, si_button, si_busy):
            conn = connect()
            try:
                try:
                    user = login_user(conn, email, password)
                finally:
                    conn.close()
            except AuthenticationError as exc:
                error(str(exc))
                return
            except (sqlite3.Error, OSError):
                error("Unable to sign in right now. Please try again.")
                return
            finally:
                conn.close()

            page.data = {"authenticated": True, "user": user}
            page.current_user_id = user["id"]
            success(f"Welcome back, {user['display_name']}!")
            on_success()

    def on_sign_up(e):
        name = su_name.value.strip() if su_name.value else ""
        email = su_email.value.strip().lower() if su_email.value else ""
        password = su_password.value if su_password.value else ""
        confirm = su_confirm.value if su_confirm.value else ""

        if not name:
            error("Please enter your display name")
            return
        if not email or "@" not in email or "." not in email.split("@")[-1]:
            error("Please enter a valid email address")
            return
        if password != confirm:
            error("Passwords do not match")
            return
        if not su_terms.value:
            error("Please accept the Terms of Service")
            return

        # bcrypt hashing is the slow part: show progress meanwhile.
        with busy_state(page, su_button, su_busy):
            try:
                conn = connect()
                try:
                    register_user(conn, name, email, password)
                finally:
                    conn.close()
            except RegistrationError as exc:
                error(str(exc))
                return
            except RuntimeError:
                error("Unable to initialize account protection. Please try again.")
                return
            except sqlite3.IntegrityError:
                error("An account with this email already exists")
                return
            except (sqlite3.Error, OSError):
                error(
                    "Unable to create your account right now. "
                    "Please try again."
                )
                return

            su_name.value = ""
            su_email.value = ""
            su_password.value = ""
            su_confirm.value = ""
            su_terms.value = False
            first_admin_action.visible = False
            success(f"Account created for {name}! Please sign in.")
            show_sign_in(None)

    # Demo accounts exist only when seeded from source
    # (scripts/seed_demo.py); hint them only when present.
    try:
        _conn = connect()
        try:
            demo_available = demo_account_exists(
                _conn, "demo.alice@codepeer.dev"
            )
        finally:
            _conn.close()
    except (sqlite3.Error, OSError):
        demo_available = False

    # ---------------- Cross links ----------------
    link_to_sign_up = text_button(
        "Sign up",
        on_click=lambda e: show_sign_up(e),
        color=BLUE_600,
    )
    link_to_sign_in = text_button(
        "Sign in",
        on_click=lambda e: show_sign_in(e),
        color=BLUE_600,
    )

    # ---------------- Forms ----------------
    si_button = primary_button(
        "Sign in",
        icon=ft.Icons.ARROW_FORWARD,
        on_click=on_sign_in,
        width=form_width,
        height=50,
    )
    si_busy = ft.Row(
        controls=[
            loading_indicator(size=18),
            ft.Text("Signing in...", size=12, color=_ds.TEXT_TERTIARY),
        ],
        visible=False,
        alignment=ft.MainAxisAlignment.CENTER,
        spacing=SPACE_SM,
        width=form_width,
    )
    su_button = primary_button(
        "Create account",
        icon=ft.Icons.PERSON_ADD,
        on_click=on_sign_up,
        width=form_width,
        height=50,
    )
    # An empty database must be bootstrapped by its one-time first admin.
    # Once that admin exists, normal student sign-up is enabled on next visit.
    su_button.disabled = needs_admin
    first_admin_action = ft.Column(
        controls=[
            ft.Text(
                "Create the first administrator before student accounts.",
                size=12,
                color=_ds.TEXT_TERTIARY,
                text_align=ft.TextAlign.CENTER,
                width=form_width,
            ),
            text_button(
                "Set up the first administrator",
                on_click=lambda e: show_first_admin_setup(e),
                color=BLUE_600,
            ),
        ],
        visible=needs_admin,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=SPACE_XS,
    )
    su_busy = ft.Row(
        controls=[
            loading_indicator(size=18),
            ft.Text("Creating account...", size=12, color=_ds.TEXT_TERTIARY),
        ],
        visible=False,
        alignment=ft.MainAxisAlignment.CENTER,
        spacing=SPACE_SM,
        width=form_width,
    )

    sign_in_col = ft.Column(
        controls=[
            eyebrow("// welcome back", color=BLUE_600),
            text_headline_large("Welcome back", color=_ds.TEXT_PRIMARY),
            text_body_medium(
                "Sign in to continue your pair session",
                color=_ds.TEXT_TERTIARY,
            ),
            ft.Container(height=SPACE_MD),
            si_email,
            si_password,
            ft.Container(
                content=ft.Row(
                    [
                        ft.Text(
                            "Peer-supported learning",
                            size=12,
                            color=_ds.TEXT_TERTIARY,
                        ),
                        ft.Icon(
                            ft.Icons.SHIELD_OUTLINED,
                            size=16,
                            color=_ds.TEXT_TERTIARY,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    width=form_width,
                ),
                padding=ft.Padding(SPACE_SM, 0, SPACE_SM, 0),
            ),
            ft.Container(height=SPACE_SM),
            si_button,
            si_busy,
            ft.Text(
                "Demo: demo.alice@codepeer.dev",
                size=11,
                color=_ds.TEXT_TERTIARY,
                text_align=ft.TextAlign.CENTER,
                width=form_width,
                visible=demo_available,
            ),
            ft.Row(
                [
                    ft.Text(
                        "Don't have an account?",
                        size=13,
                        color=_ds.TEXT_TERTIARY,
                    ),
                    link_to_sign_up,
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=SPACE_XS,
            ),
        ],
        spacing=SPACE_MD,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
    )

    sign_up_col = ft.Column(
        controls=[
            eyebrow("// join codepeer", color=BLUE_600),
            text_headline_large("Create your account", color=_ds.TEXT_PRIMARY),
            text_body_medium(
                "Join CodePeer and start learning together",
                color=_ds.TEXT_TERTIARY,
            ),
            ft.Container(height=SPACE_SM),
            su_name,
            su_email,
            su_password,
            su_confirm,
            ft.Container(
                content=ft.Row(
                    [
                        su_terms,
                        ft.Text(
                            "I agree to the Terms of Service\nand Privacy Policy",
                            size=12,
                            color=_ds.TEXT_SECONDARY,
                            width=form_width - 72,
                        ),
                    ],
                    spacing=SPACE_XS,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                width=form_width,
                padding=ft.Padding(SPACE_XS, SPACE_XS, SPACE_XS, SPACE_XS),
            ),
            su_button,
            su_busy,
            first_admin_action,
            ft.Row(
                [
                    ft.Text(
                        "Already have an account?",
                        size=13,
                        color=_ds.TEXT_TERTIARY,
                    ),
                    link_to_sign_in,
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=SPACE_XS,
            ),
        ],
        spacing=SPACE_SM,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
    )

    active_form = ft.Container(content=sign_in_col, width=form_width)

    # ---------------- Segmented toggle ----------------
    seg_sign_in = ft.Container(
        content=ft.Text(
            "Sign In",
            size=14,
            color="#FFFFFF",
            weight=ft.FontWeight.W_500,
            text_align=ft.TextAlign.CENTER,
        ),
        bgcolor=BLUE_800,
        border_radius=RADIUS_FULL,
        padding=ft.Padding(0, SPACE_SM, 0, SPACE_SM),
        expand=True,
        on_click=lambda e: show_sign_in(e),
        animate=ANIM_FADE_IN,
    )
    seg_sign_up = ft.Container(
        content=ft.Text(
            "Sign Up",
            size=14,
            color=_ds.TEXT_TERTIARY,
            weight=ft.FontWeight.W_500,
            text_align=ft.TextAlign.CENTER,
        ),
        bgcolor=None,
        border_radius=RADIUS_FULL,
        padding=ft.Padding(0, SPACE_SM, 0, SPACE_SM),
        expand=True,
        on_click=lambda e: show_sign_up(e),
        animate=ANIM_FADE_IN,
    )

    seg_row = ft.Container(
        content=ft.Row([seg_sign_in, seg_sign_up], spacing=SPACE_XS),
        bgcolor=BLUE_50,
        border=ft.Border.all(1, _ds.BORDER_SUBTLE),
        border_radius=RADIUS_FULL,
        padding=SPACE_XS,
        width=form_width,
    )

    # ---------------- Switching logic ----------------
    def paint_segment(active_is_sign_in: bool):
        seg_sign_in.bgcolor = BLUE_800 if active_is_sign_in else None
        seg_sign_in.content.color = (
            "#FFFFFF" if active_is_sign_in else _ds.TEXT_TERTIARY
        )
        seg_sign_up.bgcolor = None if active_is_sign_in else BLUE_800
        seg_sign_up.content.color = (
            _ds.TEXT_TERTIARY if active_is_sign_in else "#FFFFFF"
        )

    def show_sign_in(e):
        active_form.content = sign_in_col
        paint_segment(True)
        si_email.focus()
        page.update()

    def show_sign_up(e):
        active_form.content = sign_up_col
        paint_segment(False)
        su_name.focus()
        page.update()

    def show_first_admin_setup(e):
        active_form.content = ft.Column(
            controls=[
                _first_run_admin_view(page, on_success, form_width),
                text_button(
                    "Back to regular sign-up",
                    on_click=show_sign_up,
                    color=BLUE_600,
                ),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=SPACE_SM,
            scroll=ft.ScrollMode.ADAPTIVE,
        )
        paint_segment(False)
        page.update()

    # ---------------- Layout ----------------
    form_card = ft.Container(
        content=ft.Column(
            [
                seg_row,
                ft.Container(height=SPACE_MD),
                active_form,
            ],
            spacing=SPACE_XS,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            scroll=ft.ScrollMode.ADAPTIVE,
        ),
        width=compact_card_width,
        padding=(
            ft.Padding(SPACE_LG, SPACE_XL, SPACE_LG, SPACE_XL)
            if compact
            else ft.Padding(SPACE_XL, SPACE_XL, SPACE_XL, SPACE_XL)
        ),
        bgcolor=_ds.CARD,
        border=ft.Border.all(1, _ds.BORDER_SUBTLE),
        border_radius=RADIUS_XL,
        shadow=hard_shadow(6, "26"),
    )

    def feature_row(icon, label):
        return ft.Row(
            controls=[
                icon_box(icon, "#1FFFFFFF", "#A3B7CA", size=40, icon_size=20),
                ft.Text(label, size=14, color="#FFFFFF", expand=True),
            ],
            spacing=SPACE_MD,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

    brand_panel = ft.Container(
        visible=not compact,
        content=ft.Column(
            [
                ft.Row(
                    controls=[
                        logo_mark(48, 17),
                        ft.Column(
                            controls=[
                                ft.Text(
                                    "CodePeer",
                                    size=20,
                                    weight=ft.FontWeight.BOLD,
                                    color="#FFFFFF",
                                ),
                                mono(
                                    "PAIR · LEARN · SHIP",
                                    size=9,
                                    color=BLUE_400,
                                    weight=ft.FontWeight.BOLD,
                                ),
                            ],
                            spacing=1,
                        ),
                    ],
                    spacing=SPACE_MD,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                ft.Container(height=SPACE_LG),
                eyebrow("// peer matching workspace", color=BLUE_400),
                ft.Container(height=SPACE_SM),
                ft.Column(
                    controls=[
                        ft.Text(
                            "Pair up.",
                            size=32,
                            weight=ft.FontWeight.BOLD,
                            color="#FFFFFF",
                        ),
                        ft.Text(
                            "Level up.",
                            size=32,
                            weight=ft.FontWeight.BOLD,
                            color=BLUE_400,
                        ),
                    ],
                    spacing=SPACE_XS,
                ),
                ft.Container(height=SPACE_MD),
                text_body_medium(
                    "A student community built around shared skills, "
                    "practical support, and peer mentorship.",
                    color=TEXT_ON_DARK_DIM,
                ),
                ft.Container(height=SPACE_LG),
                code_window(
                    "pair_session.py",
                    lines=[
                        [
                            ("gap = ", CODE_PLAIN),
                            ("weakest_skill", CODE_FN),
                            ("()", CODE_PLAIN),
                        ],
                        [
                            ("peers = ", CODE_PLAIN),
                            ("find_peers", CODE_ACCENT),
                            ("(gap)", CODE_PLAIN),
                        ],
                        [("# stronger together", CODE_COMMENT)],
                    ],
                    width=292,
                ),
                ft.Container(height=SPACE_LG),
                ft.Column(
                    controls=[
                        feature_row(
                            ft.Icons.VERIFIED,
                            "Find peers with complementary skills",
                        ),
                        feature_row(
                            ft.Icons.GROUP,
                            "Build meaningful learning connections",
                        ),
                        feature_row(
                            ft.Icons.TRENDING_UP,
                            "Track progress and grow confidently",
                        ),
                    ],
                    spacing=SPACE_MD,
                ),
                ft.Container(expand=True),
                divider(color="#7593AF55"),
                ft.Container(height=SPACE_MD),
                mono(
                    "codepeer · local workspace",
                    size=10,
                    color=TEXT_ON_DARK_DIM,
                ),
            ],
            alignment=ft.MainAxisAlignment.START,
            horizontal_alignment=ft.CrossAxisAlignment.START,
        ),
        width=360,
        padding=ft.Padding(SPACE_XL, SPACE_2XL, SPACE_XL, SPACE_2XL),
        gradient=deep_gradient(),
        border=ft.Border.all(1, BLUE_800),
        border_radius=RADIUS_XL,
        shadow=hard_shadow(6, "2B"),
    )

    shell = ft.Container(
        content=ft.Row(
            [
                brand_panel,
                ft.Container(
                    content=form_card,
                    expand=True,
                    alignment=ft.Alignment(0, 0),
                ),
            ],
            spacing=SPACE_LG,
            vertical_alignment=ft.CrossAxisAlignment.STRETCH,
        ),
        width=860 if not compact else compact_card_width,
        bgcolor=_ds.CANVAS,
    )

    return ft.Container(
        content=shell,
        alignment=ft.Alignment(0, 0),
        expand=True,
        padding=SPACE_MD if compact else SPACE_XL,
        bgcolor=_ds.CANVAS,
    )

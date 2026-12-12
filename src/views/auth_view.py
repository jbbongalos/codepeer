"""Auth view with Sign In and Sign Up toggle."""

import sqlite3

import flet as ft

try:
    from auth import hash_password, verify_password
    from data.db import connect
    from data.demo_seed import DEMO_PASSWORD
    from data.repository import add_user, get_user_by_email
except ModuleNotFoundError:
    from src.auth import hash_password, verify_password
    from src.data.db import connect
    from src.data.demo_seed import DEMO_PASSWORD
    from src.data.repository import add_user, get_user_by_email

from utils.design_system import (
    ANIM_FADE_IN,
    BLUE_50,
    BLUE_400,
    BLUE_600,
    BLUE_800,
    BORDER_SUBTLE,
    CANVAS,
    CARD,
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
    TEXT_PRIMARY,
    TEXT_TERTIARY,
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


def auth_view(page: ft.Page, on_success: callable) -> ft.Container:
    """Return the Authentication (Sign In / Sign Up) screen."""

    compact = page.width is not None and page.width < 760
    form_width = 312 if compact else 360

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
        hint_text="At least 8 characters",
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
        label="I agree to the Terms of Service and Privacy Policy",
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

        # bcrypt verification is the slow part: show progress meanwhile.
        with busy_state(page, si_button, si_busy):
            try:
                conn = connect()
                try:
                    row = conn.execute(
                        "SELECT id, display_name, password_hash FROM users "
                        "WHERE email = ?",
                        (email,),
                    ).fetchone()
                finally:
                    conn.close()
            except (sqlite3.Error, OSError):
                error("Unable to sign in right now. Please try again.")
                return

            if row:
                if not verify_password(password, row["password_hash"]):
                    error("Incorrect password. Please try again.")
                    return
                page.data = {
                    "authenticated": True,
                    "user": {
                        "id": row["id"],
                        "display_name": row["display_name"],
                        "email": email,
                    },
                }
                page.current_user_id = row["id"]
                success(f"Welcome back, {row['display_name']}!")
                on_success()
            else:
                error("Email not found. Please sign up first.")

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
        if len(password) < 8:
            error("Password must be at least 8 characters")
            return
        if password != confirm:
            error("Passwords do not match")
            return
        if not su_terms.value:
            error("Please accept the Terms of Service")
            return

        # bcrypt hashing is the slow part: show progress meanwhile.
        with busy_state(page, su_button, su_busy):
            password_hash = hash_password(password)

            try:
                conn = connect()
                try:
                    existing = conn.execute(
                        "SELECT id FROM users WHERE email = ?", (email,)
                    ).fetchone()
                    if existing:
                        error("An account with this email already exists")
                        return
                    add_user(conn, name, email, password_hash)
                finally:
                    conn.close()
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
            success(f"Account created for {name}! Please sign in.")
            show_sign_in(None)

    # Demo accounts are auto-seeded on first run (see main.py +
    # data.demo_seed.seed_if_empty); hint them only when present.
    try:
        _conn = connect()
        try:
            demo_available = (
                get_user_by_email(_conn, "demo.alice@codepeer.dev") is not None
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
            ft.Text("Signing in...", size=12, color=TEXT_TERTIARY),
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
    su_busy = ft.Row(
        controls=[
            loading_indicator(size=18),
            ft.Text("Creating account...", size=12, color=TEXT_TERTIARY),
        ],
        visible=False,
        alignment=ft.MainAxisAlignment.CENTER,
        spacing=SPACE_SM,
        width=form_width,
    )

    sign_in_col = ft.Column(
        controls=[
            eyebrow("// welcome back", color=BLUE_600),
            text_headline_large("Welcome back", color=TEXT_PRIMARY),
            text_body_medium(
                "Sign in to continue your pair session",
                color=TEXT_TERTIARY,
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
                            color=TEXT_TERTIARY,
                        ),
                        ft.Icon(
                            ft.Icons.SHIELD_OUTLINED,
                            size=16,
                            color=TEXT_TERTIARY,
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
                f"Demo: demo.alice@codepeer.dev · {DEMO_PASSWORD}",
                size=11,
                color=TEXT_TERTIARY,
                text_align=ft.TextAlign.CENTER,
                width=form_width,
                visible=demo_available,
            ),
            ft.Row(
                [
                    ft.Text(
                        "Don't have an account?",
                        size=13,
                        color=TEXT_TERTIARY,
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
            text_headline_large("Create your account", color=TEXT_PRIMARY),
            text_body_medium(
                "Join CodePeer and start learning together",
                color=TEXT_TERTIARY,
            ),
            ft.Container(height=SPACE_SM),
            su_name,
            su_email,
            su_password,
            su_confirm,
            ft.Container(
                content=su_terms,
                width=form_width,
                padding=ft.Padding(SPACE_XS, SPACE_XS, SPACE_XS, SPACE_XS),
            ),
            su_button,
            su_busy,
            ft.Row(
                [
                    ft.Text(
                        "Already have an account?",
                        size=13,
                        color=TEXT_TERTIARY,
                    ),
                    link_to_sign_in,
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=SPACE_XS,
            ),
        ],
        spacing=SPACE_MD,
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
            color=TEXT_TERTIARY,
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
        border=ft.Border.all(1, BORDER_SUBTLE),
        border_radius=RADIUS_FULL,
        padding=SPACE_XS,
        width=form_width,
    )

    # ---------------- Switching logic ----------------
    def paint_segment(active_is_sign_in: bool):
        seg_sign_in.bgcolor = BLUE_800 if active_is_sign_in else None
        seg_sign_in.content.color = (
            "#FFFFFF" if active_is_sign_in else TEXT_TERTIARY
        )
        seg_sign_up.bgcolor = None if active_is_sign_in else BLUE_800
        seg_sign_up.content.color = (
            TEXT_TERTIARY if active_is_sign_in else "#FFFFFF"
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
        width=312 if compact else 440,
        padding=(
            ft.Padding(SPACE_LG, SPACE_XL, SPACE_LG, SPACE_XL)
            if compact
            else ft.Padding(SPACE_XL, SPACE_2XL, SPACE_XL, SPACE_2XL)
        ),
        bgcolor=CARD,
        border=ft.Border.all(1, BORDER_SUBTLE),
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
        width=860 if not compact else 440,
        bgcolor=CANVAS,
    )

    return ft.Container(
        content=shell,
        alignment=ft.Alignment(0, 0),
        expand=True,
        padding=SPACE_MD if compact else SPACE_XL,
        bgcolor=CANVAS,
    )

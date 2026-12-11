"""Auth view with Sign In and Sign Up toggle."""

import sqlite3

import flet as ft

try:
    from auth import hash_password, verify_password
    from data.db import connect
    from data.repository import add_user
    from utils.ui_helpers import show_snack
except ModuleNotFoundError:
    from src.auth import hash_password, verify_password
    from src.data.db import connect
    from src.data.repository import add_user
    from src.utils.ui_helpers import show_snack


BLUE = ft.Colors.BLUE_600
INK = "#111827"
MUTED = "#6B7280"
BG = "#F4F6FB"
LINE = "#E5E7EB"


def auth_view(page: ft.Page, on_success: callable) -> ft.Container:
    """Return the Authentication (Sign In / Sign Up) screen."""

    # ---------------- Sign In form ----------------
    si_email = ft.TextField(label="Email", width=340)
    si_password = ft.TextField(
        label="Password",
        password=True,
        can_reveal_password=True,
        width=340,
    )

    # ---------------- Sign Up form ----------------
    su_name = ft.TextField(label="Display Name", width=340)
    su_email = ft.TextField(label="Email", width=340)
    su_password = ft.TextField(
        label="Password (min 8 chars)",
        password=True,
        can_reveal_password=True,
        width=340,
    )
    su_confirm = ft.TextField(
        label="Confirm Password",
        password=True,
        can_reveal_password=True,
        width=340,
    )
    su_terms = ft.Checkbox(
        label="I agree to the Terms of Service and Privacy Policy",
        value=False,
    )

    def error(message: str):
        show_snack(page, message, ft.Colors.RED_600)

    def success(message: str):
        show_snack(page, message, ft.Colors.GREEN_600)

    def on_sign_in(e):
        email = si_email.value.strip().lower() if si_email.value else ""
        password = si_password.value if si_password.value else ""
        if not email or not password:
            error("Please enter both email and password")
            return

        try:
            conn = connect()
            try:
                row = conn.execute(
                    "SELECT id, display_name, password_hash FROM users WHERE email = ?",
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
            error("Unable to create your account right now. Please try again.")
            return

        su_name.value = ""
        su_email.value = ""
        su_password.value = ""
        su_confirm.value = ""
        su_terms.value = False
        success(f"Account created for {name}! Please sign in.")
        show_sign_in(None)

    # ---------------- Cross links ----------------
    link_to_sign_up = ft.TextButton(
        "Sign up",
        on_click=lambda e: show_sign_up(e),
        style=ft.ButtonStyle(color=BLUE),
    )
    link_to_sign_in = ft.TextButton(
        "Sign in",
        on_click=lambda e: show_sign_in(e),
        style=ft.ButtonStyle(color=BLUE),
    )

    # ---------------- Forms ----------------
    sign_in_col = ft.Column(
        visible=True,
        controls=[
            ft.Text("Welcome back", size=22, weight=ft.FontWeight.BOLD, color=INK),
            ft.Text("Sign in to continue to CodePeer", size=13, color=MUTED),
            ft.Container(height=8),
            si_email,
            si_password,
            ft.Container(height=4),
            ft.ElevatedButton(
                "Sign In",
                on_click=on_sign_in,
                width=340,
                height=44,
                style=ft.ButtonStyle(bgcolor=BLUE, color=ft.Colors.WHITE),
            ),
            ft.Row(
                [
                    ft.Text("Don't have an account?", size=13, color=MUTED),
                    link_to_sign_up,
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=0,
            ),
        ],
        spacing=10,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
    )

    sign_up_col = ft.Column(
        visible=False,
        controls=[
            ft.Text("Create your account", size=22, weight=ft.FontWeight.BOLD, color=INK),
            ft.Text("Join CodePeer and start learning together", size=13, color=MUTED),
            ft.Container(height=8),
            su_name,
            su_email,
            su_password,
            su_confirm,
            ft.Container(
                content=su_terms,
                width=340,
                padding=ft.Padding(0, 4, 0, 4),
            ),
            ft.Container(height=2),
            ft.ElevatedButton(
                "Sign Up",
                on_click=on_sign_up,
                width=340,
                height=44,
                style=ft.ButtonStyle(bgcolor=BLUE, color=ft.Colors.WHITE),
            ),
            ft.Row(
                [
                    ft.Text("Already have an account?", size=13, color=MUTED),
                    link_to_sign_in,
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=0,
            ),
        ],
        spacing=10,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
    )

    # ---------------- Segmented toggle ----------------
    seg_sign_in = ft.Container(
        content=ft.Text("Sign In", size=14, color=ft.Colors.WHITE,
                        weight=ft.FontWeight.W_500, text_align=ft.TextAlign.CENTER),
        bgcolor=BLUE,
        border_radius=9,
        padding=ft.Padding(0, 10, 0, 10),
        expand=True,
        on_click=lambda e: show_sign_in(e),
    )
    seg_sign_up = ft.Container(
        content=ft.Text("Sign Up", size=14, color=MUTED,
                        weight=ft.FontWeight.W_500, text_align=ft.TextAlign.CENTER),
        bgcolor=None,
        border_radius=9,
        padding=ft.Padding(0, 10, 0, 10),
        expand=True,
        on_click=lambda e: show_sign_up(e),
    )

    seg_row = ft.Container(
        content=ft.Row([seg_sign_in, seg_sign_up], spacing=4),
        bgcolor="#EEF2F7",
        border_radius=11,
        padding=4,
        width=340,
    )

    # ---------------- Switching logic ----------------
    def paint_segment(active_is_sign_in: bool):
        seg_sign_in.bgcolor = BLUE if active_is_sign_in else None
        seg_sign_in.content.color = ft.Colors.WHITE if active_is_sign_in else MUTED
        seg_sign_up.bgcolor = None if active_is_sign_in else BLUE
        seg_sign_up.content.color = MUTED if active_is_sign_in else ft.Colors.WHITE

    def show_sign_in(e):
        sign_in_col.visible = True
        sign_up_col.visible = False
        paint_segment(True)
        page.update()

    def show_sign_up(e):
        sign_in_col.visible = False
        sign_up_col.visible = True
        paint_segment(False)
        page.update()

    # ---------------- Layout ----------------
    card = ft.Container(
        content=ft.Column(
            [
                seg_row,
                ft.Container(height=8),
                sign_in_col,
                sign_up_col,
            ],
            spacing=6,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        width=420,
        padding=32,
        bgcolor=ft.Colors.WHITE,
        border_radius=18,
    )

    return ft.Container(
        content=ft.Column(
            [
                ft.Container(
                    content=ft.Icon(ft.Icons.SCHOOL, size=26, color=BLUE),
                    width=52,
                    height=52,
                    bgcolor="#E8F0FE",
                    border_radius=14,
                    alignment=ft.Alignment(0, 0),
                ),
                ft.Container(height=12),
                ft.Text("CodePeer", size=30, weight=ft.FontWeight.BOLD, color=INK),
                ft.Text("Student-to-student peer mentorship", size=13, color=MUTED),
                ft.Container(height=22),
                card,
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            scroll=ft.ScrollMode.AUTO,
        ),
        alignment=ft.Alignment(0, 0),
        expand=True,
        padding=24,
        bgcolor=BG,
    )
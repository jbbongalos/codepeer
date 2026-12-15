import os
import sqlite3
import sys
from pathlib import Path

import flet as ft

# Flet packages this root entry point separately from the application modules.
sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src")
)

from app_info import APP_NAME, APP_VERSION
from data.db import connect, create_schema
from security.auth import get_session_user
from utils import design_system as _ds
from utils.design_system import (
    BLUE_50,
    BLUE_400,
    BLUE_600,
    BLUE_800,
    CANVAS,
    avatar,
    deep_gradient,
    divider,
    get_snackbar_style,
    hard_shadow,
    logo_mark,
    mono,
)
from utils.logging_setup import setup_logging
from viewmodels.shared_state import SharedAppState
from views.about import about_view
from views.admin import admin_view
from views.assessments import assessments_view
from views.audit_viewer import audit_viewer_view
from views.auth_view import auth_view
from views.home import home_view
from views.matches import matches_view
from views.matching import matching_view
from views.skills import skills_view
from views.summary import summary_view

DARK_CANVAS = "#0E1E33"

NAV_ITEMS = [
    (ft.Icons.DASHBOARD, "Dashboard", "dashboard"),
    (ft.Icons.SCHOOL, "Find Peers", "find-peers"),
    (ft.Icons.HANDSHAKE, "My Matches", "my-matches"),
    (ft.Icons.ASSESSMENT, "Assessments", "assessments"),
    (ft.Icons.LIST, "Skills", "skills"),
    (ft.Icons.BAR_CHART, "Summary", "summary"),
    (ft.Icons.MANAGE_ACCOUNTS, "Admin", "admin"),
    (ft.Icons.FACT_CHECK, "Audit Log", "audit-log"),
    (ft.Icons.INFO, "About", "about"),
]

VIEWS = [
    home_view,
    matching_view,
    matches_view,
    assessments_view,
    skills_view,
    summary_view,
    admin_view,
    audit_viewer_view,
    about_view,
]


def main(page: ft.Page):
    logger = setup_logging()
    logger.info("CodePeer starting")
    # Ensure the database schema exists before any view runs.
    try:
        # Initialize key material before connect() creates a fresh database.
        from security.crypto import load_keys

        load_keys()
        conn = connect()
        create_schema(conn)
        tables = [
            r[0]
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        ]
        conn.close()
        logger.info("Database schema ready. Tables: %s", tables)
    except (sqlite3.Error, OSError, RuntimeError) as exc:
        logger.error("Schema setup failed: %s", exc)

    page.title = APP_NAME
    try:
        _here = Path(__file__).resolve().parent
        for _icon in (
            _here / "assets" / "icon.ico",
            _here / "src" / "assets" / "icon.ico",
        ):
            if _icon.is_file():
                page.window.icon = str(_icon)
                break
    except (OSError, AttributeError, ValueError):
        pass
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 0
    page.bgcolor = CANVAS
    page.theme = ft.Theme(
        color_scheme_seed=BLUE_600,
        scaffold_bgcolor=CANVAS,
        navigation_bar_theme=ft.NavigationBarTheme(
            bgcolor=BLUE_800,
            indicator_color=BLUE_50,
            label_text_style=ft.TextStyle(
                color="#FFFFFF", size=11, weight=ft.FontWeight.W_600
            ),
        ),
    )

    def current_user():
        data = page.data if isinstance(page.data, dict) else {}
        user = data.get("user", {}) if data else {}
        return user if isinstance(user, dict) else {}

    def session_still_valid() -> bool:
        """Re-read the session user from the DB.

        A deactivated account, an expired session, or a cleared token
        fails closed here, so every view switch re-checks access.
        """
        user = current_user()
        user_id = user.get("id") or getattr(page, "current_user_id", None)
        token = user.get("session_token")
        if not user_id or not token:
            return False
        conn = connect()
        try:
            return get_session_user(conn, user_id, token) is not None
        except (sqlite3.Error, OSError):
            return False
        finally:
            conn.close()

    def apply_theme(dark: bool):
        """Apply the light/dark page theme."""
        _ds.set_theme(dark)
        page.theme_mode = ft.ThemeMode.DARK if dark else ft.ThemeMode.LIGHT
        bg = DARK_CANVAS if dark else CANVAS
        page.bgcolor = bg
        page.theme = ft.Theme(
            color_scheme_seed=BLUE_600,
            scaffold_bgcolor=bg,
            navigation_bar_theme=ft.NavigationBarTheme(
                bgcolor=BLUE_800,
                indicator_color=BLUE_50,
                label_text_style=ft.TextStyle(
                    color="#FFFFFF", size=11, weight=ft.FontWeight.W_600
                ),
            ),
        )

    def apply_saved_theme():
        """Load and apply the signed-in user's saved theme preference."""
        user_id = current_user().get("id") or getattr(
            page, "current_user_id", None
        )
        if not user_id:
            return
        conn = connect()
        try:
            from services.auth_service import get_theme_preference

            apply_theme(get_theme_preference(conn, user_id) == "dark")
        except (sqlite3.Error, OSError, RuntimeError, ImportError):
            pass  # keep the default light theme
        finally:
            conn.close()

    # switch_view lives in build_main_app; the sidebar (defined here)
    # reaches it through this holder once the shell is built.
    nav_handler = {"fn": None, "index": 0}

    def toggle_theme():
        """Flip light/dark, persist the preference, and rebuild the view."""
        dark = page.theme_mode != ft.ThemeMode.DARK
        user_id = current_user().get("id") or getattr(
            page, "current_user_id", None
        )
        if user_id:
            conn = connect()
            try:
                from services.auth_service import set_theme_preference

                set_theme_preference(
                    conn, user_id, "dark" if dark else "light"
                )
            except (
                sqlite3.Error,
                OSError,
                RuntimeError,
                ValueError,
                PermissionError,
            ):
                page.show_dialog(
                    get_snackbar_style(
                        "Could not save theme preference.", BLUE_600
                    )
                )
                return
            finally:
                conn.close()
        apply_theme(dark)
        build_main_app()
        if nav_handler["index"]:
            nav_handler["fn"](nav_handler["index"])
        page.update()

    def confirm_logout():
        """Ask before signing out (accidental taps keep the session)."""
        page.show_dialog(
            ft.AlertDialog(
                title=ft.Text("Sign out?"),
                content=ft.Text(
                    "You will be signed out of CodePeer on this device."
                ),
                actions=[
                    ft.TextButton(
                        "Cancel", on_click=lambda e: page.pop_dialog()
                    ),
                    ft.ElevatedButton(
                        "Sign out",
                        on_click=lambda e: (
                            page.pop_dialog(),
                            logout(),
                        ),
                    ),
                ],
                modal=True,
            )
        )
        page.update()

    def build_sidebar(selected: int, width: int):
        user = current_user()
        name = user.get("display_name") or "Guest"
        email = user.get("email") or "not signed in"
        role = (user.get("role") or "student").upper()

        nav_controls = []
        for i, (icon, label, _slug) in enumerate(NAV_ITEMS):
            is_selected = i == selected
            nav_controls.append(
                ft.Container(
                    content=ft.Row(
                        controls=[
                            ft.Icon(
                                icon,
                                size=20,
                                color=BLUE_400
                                if is_selected
                                else "#A3B7CA",
                            ),
                            ft.Text(
                                label,
                                size=13,
                                weight=ft.FontWeight.W_600,
                                color="#FFFFFF"
                                if is_selected
                                else "#D1DBE4",
                                expand=True,
                            ),
                            mono(
                                f"0{i + 1}",
                                size=10,
                                color=BLUE_400
                                if is_selected
                                else "#7593AF",
                            ),
                        ],
                        spacing=12,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    bgcolor="#1FFFFFFF" if is_selected else None,
                    border=ft.Border(
                        left=ft.BorderSide(
                            3, BLUE_400 if is_selected else ft.Colors.TRANSPARENT
                        )
                    ),
                    border_radius=10,
                    padding=ft.Padding(12, 10, 12, 10),
                    on_click=lambda e, idx=i: (
                        nav_handler["fn"](idx)
                        if nav_handler["fn"] is not None
                        else None
                    ),
                    ink=True,
                    animate=ft.Animation(
                        160, ft.AnimationCurve.EASE_OUT
                    ),
                )
            )

        return ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        logo_mark(46, 16),
                        ft.Column(
                            controls=[
                                ft.Text(
                                    APP_NAME,
                                    size=19,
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
                    spacing=12,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                ft.Container(height=26),
                mono("// WORKSPACE", size=10, color="#A3B7CA"),
                ft.Container(height=10),
                ft.Container(
                    expand=True,
                    content=ft.Column(
                        controls=nav_controls,
                        spacing=4,
                        scroll=ft.ScrollMode.AUTO,
                    ),
                ),
                divider(color="#7593AF55"),
                ft.Container(height=14),
                ft.Row(
                    controls=[
                        avatar(
                            name,
                            size=42,
                            bg=BLUE_50,
                            fg=BLUE_800,
                        ),
                        ft.Column(
                            controls=[
                                ft.Text(
                                    name,
                                    size=13,
                                    weight=ft.FontWeight.W_600,
                                    color="#FFFFFF",
                                    max_lines=1,
                                ),
                                mono(
                                    email,
                                    size=10,
                                    color="#A3B7CA",
                                    max_lines=1,
                                    overflow=ft.TextOverflow.ELLIPSIS,
                                ),
                                mono(
                                    role,
                                    size=9,
                                    color="#7593AF",
                                    max_lines=1,
                                ),
                            ],
                            spacing=1,
                            expand=True,
                        ),
                        ft.IconButton(
                            icon=(
                                ft.Icons.LIGHT_MODE
                                if page.theme_mode == ft.ThemeMode.DARK
                                else ft.Icons.DARK_MODE
                            ),
                            tooltip="Toggle dark mode",
                            icon_color="#A3B7CA",
                            on_click=lambda e: toggle_theme(),
                        ),
                        ft.IconButton(
                            icon=ft.Icons.LOGOUT,
                            tooltip="Sign out",
                            icon_color="#A3B7CA",
                            on_click=lambda e: confirm_logout(),
                        ),
                    ],
                    spacing=12,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                ft.Container(height=14),
                mono(
                    f"v{APP_VERSION} · local workspace",
                    size=10,
                    color="#7593AF",
                ),
            ],
            spacing=0,
        )

    def build_main_app():
        page.clean()
        page._codepeer_shared_state = SharedAppState()
        page._codepeer_view_cache = {}
        page._codepeer_current_view = 0
        page._codepeer_view_indexes = {
            "dashboard": 0,
            "assessments": 3,
            "skills": 4,
        }
        content_box = ft.Container(expand=True)
        breadcrumb = mono(
            "codepeer / dashboard",
            size=12,
            color=_ds.TEXT_SECONDARY,
            max_lines=1,
            overflow=ft.TextOverflow.ELLIPSIS,
        )

        def topbar(show_user=True, show_logout=False):
            # Phone widths cannot fit breadcrumb + pill + two icon
            # buttons at 24px padding: the breadcrumb shrinks (ellipsis)
            # into the leftover flex space, the decorative pill drops,
            # and padding narrows. Desktop keeps the original top bar.
            compact = page.width is not None and page.width < 700
            controls = [
                ft.Container(content=breadcrumb, expand=True),
            ]
            if not compact:
                controls.append(ft.Container(width=12))
                controls.append(
                    ft.Container(
                        content=mono(
                            "LOCAL-FIRST",
                            size=9,
                            color=BLUE_800,
                            weight=ft.FontWeight.BOLD,
                        ),
                        bgcolor=BLUE_50,
                        border_radius=9999,
                        padding=ft.Padding(10, 4, 10, 4),
                    )
                )
            if show_user:
                user = current_user()
                controls.append(ft.Container(width=12))
                controls.append(
                    avatar(
                        user.get("display_name") or "?",
                        size=30,
                        bg=BLUE_50,
                        fg=BLUE_800,
                    )
                )
            if show_logout:
                controls.append(ft.Container(width=8))
                controls.append(
                    ft.IconButton(
                        icon=(
                            ft.Icons.LIGHT_MODE
                            if page.theme_mode == ft.ThemeMode.DARK
                            else ft.Icons.DARK_MODE
                        ),
                        tooltip="Toggle dark mode",
                        icon_color=BLUE_600,
                        on_click=lambda e: toggle_theme(),
                    )
                )
                controls.append(ft.Container(width=8))
                controls.append(
                    ft.IconButton(
                        icon=ft.Icons.LOGOUT,
                        tooltip="Sign out",
                        icon_color=BLUE_600,
                        on_click=lambda e: confirm_logout(),
                    )
                )
            return ft.Container(
                content=ft.Row(
                    controls=controls,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                padding=ft.Padding(
                    12 if compact else 24,
                    12,
                    12 if compact else 24,
                    12,
                ),
                bgcolor=_ds.CARD,
                border=ft.Border(
                    bottom=ft.BorderSide(1, "#A3B7CA59")
                ),
            )

        def switch_view(index: int):
            if not session_still_valid():
                logout()
                return
            nav_handler["index"] = index
            page._codepeer_current_view = index
            mobile_nav = nav_handler.get("mobile_nav")
            if mobile_nav is not None:
                mobile_nav.selected_index = min(4, index)
            try:
                view_cache = page._codepeer_view_cache
                if index not in view_cache:
                    view_cache[index] = VIEWS[index](page)
                content_box.content = view_cache[index]
            except (RuntimeError, ValueError, TypeError):
                # Full detail goes to the log file only: the user
                # never sees a traceback or internal error text.
                logger.exception("View failed to load")
                content_box.content = ft.Container(
                    content=ft.Column(
                        controls=[
                            mono(
                                "// error loading view",
                                size=12,
                                color="#FF6B57",
                            ),
                            ft.Container(height=10),
                            ft.Text(
                                "This screen could not be loaded. "
                                "Please try another screen, or restart "
                                "the app if the problem continues.",
                                size=14,
                                weight=ft.FontWeight.W_600,
                                color="#C0452F",
                            ),
                        ],
                        scroll=ft.ScrollMode.AUTO,
                    ),
                    padding=24,
                )
            slug = NAV_ITEMS[index][2]
            breadcrumb.value = f"codepeer / {slug}"
            if sidebar_box is not None:
                sidebar_box.content = build_sidebar(
                    index, sidebar_box.width or 264
                )
            page.update()

        # Views (e.g. dashboard CTAs) navigate through the shell.
        page.switch_view = switch_view
        nav_handler["fn"] = switch_view

        is_mobile = page.width is not None and page.width < 700
        sidebar_box = None
        nav_handler["is_mobile"] = is_mobile

        def on_resize(e):
            """Rebuild the shell when the window crosses phone width.

            The mobile/desktop choice is made once at build time; without
            this, rotating the APK (or resizing the desktop window, or
            the width arriving after an initial None) keeps the stale
            layout squeezed into the new width. Views also read
            page.width at build time, so a rebuild reflows them too.
            """
            if page.width is None or nav_handler["fn"] is None:
                return
            if (page.width < 700) == nav_handler.get("is_mobile", is_mobile):
                return
            index = nav_handler["index"]
            build_main_app()
            if index:
                nav_handler["fn"](index)

        page.on_resize = on_resize

        def show_more_menu():
            """Overflow menu for secondary sections on mobile.

            The bottom bar keeps the four primary destinations; the
            remaining sections live here so tap targets stay usable
            at phone widths (9 destinations would squeeze to ~40px).
            """
            items = []
            for idx, (icon, label, _slug) in enumerate(NAV_ITEMS):
                if idx < 4:
                    continue
                items.append(
                    ft.ListTile(
                        leading=ft.Icon(icon, color=BLUE_600),
                        title=ft.Text(label),
                        on_click=lambda e, i=idx: (
                            page.pop_dialog(),
                            switch_view(i),
                        ),
                    )
                )
            page.show_dialog(
                ft.AlertDialog(
                    title=ft.Text("More"),
                    content=ft.Column(controls=items, tight=True),
                )
            )
            page.update()

        def on_mobile_nav(e):
            idx = e.control.selected_index
            if idx >= 4:
                show_more_menu()
                e.control.selected_index = (
                    min(4, nav_handler["index"])
                )
                page.update()
            else:
                switch_view(idx)

        if is_mobile:
            mobile_destinations = [
                ft.NavigationBarDestination(
                    icon=ft.Icon(icon, size=22, color="#A3B7CA"),
                    selected_icon=ft.Icon(icon, size=22, color=BLUE_800),
                    label=label,
                )
                for icon, label, _slug in NAV_ITEMS[:4]
            ]
            mobile_destinations.append(
                ft.NavigationBarDestination(
                    icon=ft.Icon(ft.Icons.MORE_HORIZ, size=22, color="#A3B7CA"),
                    selected_icon=ft.Icon(
                        ft.Icons.MORE_HORIZ, size=22, color=BLUE_800
                    ),
                    label="More",
                )
            )
            nav = ft.NavigationBar(
                selected_index=(
                    min(4, nav_handler["index"])
                ),
                bgcolor=BLUE_800,
                indicator_color=BLUE_50,
                destinations=mobile_destinations,
                on_change=on_mobile_nav,
            )
            nav_handler["mobile_nav"] = nav
            page.add(
                ft.Column(
                    [topbar(show_user=False, show_logout=True), content_box, nav],
                    expand=True,
                    spacing=0,
                )
            )
        else:
            sidebar_width = 264 if (page.width or 1200) >= 1100 else 228
            sidebar_box = ft.Container(
                content=build_sidebar(0, sidebar_width),
                width=sidebar_width,
                gradient=deep_gradient(),
                padding=ft.Padding(20, 24, 20, 20),
                shadow=hard_shadow(4, "26"),
            )
            page.add(
                ft.Row(
                    [
                        sidebar_box,
                        ft.Column(
                            [topbar(), content_box],
                            expand=True,
                            spacing=0,
                        ),
                    ],
                    expand=True,
                    spacing=0,
                    vertical_alignment=ft.CrossAxisAlignment.STRETCH,
                )
            )
        switch_view(0)
        page.update()

    def on_auth_success():
        apply_saved_theme()
        page.clean()
        build_main_app()

    auth_layout_state = {
        "compact": page.width is not None and page.width < 760
    }

    def on_auth_resize(e):
        """Rebuild the unauthenticated layout at its compact breakpoint."""
        if page.width is None:
            return
        compact = page.width < 760
        if compact == auth_layout_state["compact"]:
            return
        auth_layout_state["compact"] = compact
        page.clean()
        page.add(auth_view(page, on_auth_success))
        page.update()

    def show_auth_screen():
        """Show authentication and keep it responsive before sign-in."""
        auth_layout_state["compact"] = (
            page.width is not None and page.width < 760
        )
        page.on_resize = on_auth_resize
        page.clean()
        page.add(auth_view(page, on_auth_success))
        page.update()

    def logout():
        """Revoke the database session and return to the sign-in screen."""
        data = page.data if isinstance(page.data, dict) else {}
        user = data.get("user", {}) if data else {}
        user_id = user.get("id") if isinstance(user, dict) else None
        token = user.get("session_token") if isinstance(user, dict) else None
        if user_id and token:
            try:
                conn = connect()
                try:
                    from services.auth_service import logout_user

                    logout_user(conn, user_id, token)
                finally:
                    conn.close()
            except (sqlite3.Error, OSError, RuntimeError) as exc:
                logger.warning("Could not revoke session during logout: %s", exc)
        page.data = {}
        try:
            del page.current_user_id
        except AttributeError:
            pass
        nav_handler["fn"] = None
        nav_handler["index"] = 0
        apply_theme(False)  # sign-in screen always uses the light theme
        show_auth_screen()

    # Initial screen: Auth
    show_auth_screen()


if __name__ == "__main__":
    ft.run(main)

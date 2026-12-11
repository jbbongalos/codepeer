import os
import sqlite3
import sys

import flet as ft

# Flet packages this root entry point separately from the application modules.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from app_info import APP_NAME
from utils.logging_setup import setup_logging
from views.about import about_view
from views.assessments import assessments_view
from views.auth_view import auth_view
from views.home import home_view
from views.matches import matches_view
from views.matching import matching_view
from views.skills import skills_view
from views.summary import summary_view

from data.db import connect, create_schema


def main(page: ft.Page):
    logger = setup_logging()
    logger.info("CodePeer starting")
    # Ensure the database schema exists before any view runs.
    try:
        conn = connect()
        create_schema(conn)
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        conn.close()
        logger.info("Database schema ready. Tables: %s", tables)
    except (sqlite3.Error, OSError) as exc:
        logger.error("Schema setup failed: %s", exc)
    page.title = APP_NAME
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 0

    def build_main_app():
        page.clean()
        dest = [
            ft.NavigationRailDestination(icon=ft.Icons.DASHBOARD, label="Dashboard"),
            ft.NavigationRailDestination(icon=ft.Icons.SCHOOL, label="Find Peers"),
            ft.NavigationRailDestination(icon=ft.Icons.HANDSHAKE, label="My Matches"),
            ft.NavigationRailDestination(icon=ft.Icons.ASSESSMENT, label="Skill Assessments"),
            ft.NavigationRailDestination(icon=ft.Icons.LIST, label="Skills"),
            ft.NavigationRailDestination(icon=ft.Icons.BAR_CHART, label="Summary"),
            ft.NavigationRailDestination(icon=ft.Icons.INFO, label="About"),
        ]

        views = [
            home_view,
            matching_view,
            matches_view,
            assessments_view,
            skills_view,
            summary_view,
            about_view,
        ]

        content_box = ft.Container(expand=True, padding=20)

        def switch_view(index: int):
            try:
                content_box.content = views[index](page)
            except (RuntimeError, ValueError, TypeError) as exc:
                import traceback
                tb = traceback.format_exc()
                print(tb)
                content_box.content = ft.Column([
                    ft.Text("Error loading view:", color=ft.Colors.RED_600, weight=ft.FontWeight.BOLD),
                    ft.Text(str(exc), color=ft.Colors.RED_600),
                    ft.Text(tb, size=10, color=ft.Colors.GREY_600),
                ], scroll=ft.ScrollMode.AUTO)
            page.update()

        is_mobile = page.width is not None and page.width < 600

        if is_mobile:
            nav = ft.NavigationBar(
                selected_index=0,
                destinations=[
                    ft.NavigationBarDestination(icon=ft.Icons.DASHBOARD, label="Home"),
                    ft.NavigationBarDestination(icon=ft.Icons.SCHOOL, label="Peers"),
                    ft.NavigationBarDestination(icon=ft.Icons.HANDSHAKE, label="Matches"),
                    ft.NavigationBarDestination(icon=ft.Icons.ASSESSMENT, label="Assess"),
                    ft.NavigationBarDestination(icon=ft.Icons.LIST, label="Skills"),
                    ft.NavigationBarDestination(icon=ft.Icons.BAR_CHART, label="Summary"),
                    ft.NavigationBarDestination(icon=ft.Icons.INFO, label="About"),
                ],
            )

            def on_nav_change(e):
                switch_view(e.control.selected_index)
                page.update()

            nav.on_change = on_nav_change
            switch_view(0)

            page.add(
                ft.Column(
                    [content_box, nav],
                    expand=True,
                )
            )
        else:
            nav = ft.NavigationRail(
                selected_index=0,
                label_type=ft.NavigationRailLabelType.ALL,
                min_width=100,
                min_extended_width=320,
                leading=ft.Text(APP_NAME, weight=ft.FontWeight.BOLD, size=18),
                group_alignment=-0.9,
                destinations=dest,
            )

            def on_nav_change(e):
                switch_view(e.control.selected_index)
                page.update()

            nav.on_change = on_nav_change
            switch_view(0)

            page.add(
                ft.Row(
                    [nav, ft.VerticalDivider(width=1), content_box],
                    expand=True,
                )
            )
        page.update()

    def on_auth_success():
        page.clean()
        build_main_app()

    # Initial screen: Auth
    page.add(auth_view(page, on_auth_success))
    page.update()


if __name__ == "__main__":
    ft.run(main)

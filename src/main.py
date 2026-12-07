import os
import sys

import flet as ft

from app_info import APP_NAME
from views.about import about_view
from views.assessments import assessments_view
from views.auth_view import auth_view
from views.home import home_view
from views.matches import matches_view
from views.matching import matching_view

# Add the current directory to Python path so imports work when running this file directly
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main(page: ft.Page):
    page.title = APP_NAME
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 0

    def build_main_app():
        page.clean()
        dest = [
            ft.NavigationRailDestination(icon=ft.Icons.DASHBOARD, label="Dashboard"),
            ft.NavigationRailDestination(icon=ft.Icons.SCHOOL, label="Find Mentors"),
            ft.NavigationRailDestination(icon=ft.Icons.HANDSHAKE, label="My Mentorships"),
            ft.NavigationRailDestination(icon=ft.Icons.ASSESSMENT, label="Skill Assessments"),
            ft.NavigationRailDestination(icon=ft.Icons.INFO, label="About"),
        ]

        nav = ft.NavigationRail(
            selected_index=0,
            label_type=ft.NavigationRailLabelType.ALL,
            min_width=100,
            min_extended_width=320,
            leading=ft.Text(APP_NAME, weight=ft.FontWeight.BOLD, size=18),
            group_alignment=-0.9,
            destinations=dest,
        )

        views = [
            home_view,
            matching_view,
            matches_view,
            assessments_view,
            about_view,
        ]

        content_box = ft.Container(expand=True, padding=20)

        def switch_view(index: int):
            content_box.content = views[index](page)

        def on_nav_change(e):
            index = e.control.selected_index
            switch_view(index)
            page.update()

        nav.on_change = on_nav_change
        switch_view(0)

        page.add(
            ft.Row(
                [
                    nav,
                    ft.VerticalDivider(width=1),
                    content_box,
                ],
                expand=True,
            )
        )
        page.update()

    def on_auth_success():
        build_main_app()

    # Initial screen: Auth
    page.add(auth_view(page, on_auth_success))


if __name__ == "__main__":
    ft.run(main)

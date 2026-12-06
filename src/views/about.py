"""About view showing app name, version, team, and courses."""

import flet as ft

from app_info import APP_NAME, APP_VERSION


def about_view(page: ft.Page) -> ft.Container:
    """Return the About screen with app name, version, team, and courses."""
    return ft.Container(
        content=ft.Column(
            controls=[
                ft.Text("About CodePeer", size=24, weight=ft.FontWeight.BOLD),
                ft.Divider(),
                ft.Text(f"App: {APP_NAME}", size=18),
                ft.Text(f"Version: {APP_VERSION}", size=18),
                ft.Divider(),
                ft.Text("Team Members", size=18, weight=ft.FontWeight.BOLD),
                ft.Text("Jake Laurence Pontanal - Frontend Developer"),
                ft.Text("Joshua Benedict Bongalos - Backend / Database Developer"),
                ft.Text("Kurt Hearick Mangente - Integration / Packaging Developer"),
                ft.Divider(),
                ft.Text("Courses", size=18, weight=ft.FontWeight.BOLD),
                ft.Text("CCCS 106 - Application Development and Emerging Technologies"),
                ft.Text("CS 3110 - Software Engineering 1"),
            ],
            spacing=12,
            alignment=ft.MainAxisAlignment.START,
        ),
        padding=40,
        expand=True,
    )

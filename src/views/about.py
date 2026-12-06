import flet as ft

APP_VERSION = "0.1.0"


def about_view(page: ft.Page) -> ft.Column:
    """Return the About screen with the app name, version, team, and courses."""
    return ft.Column(
        controls=[
            ft.Text("CodePeer", size=22, weight=ft.FontWeight.BOLD),
            ft.Text(f"Version {APP_VERSION}"),
            ft.Text("Team: fill in the three names"),
            ft.Text("Courses: CCCS 106, CS 3110, CS 319"),
        ],
        spacing=8,
    )

import flet as ft
from src.app_info import APP_NAME, APP_VERSION

def main(page: ft.Page):
    page.title = APP_NAME
    page.theme_mode = ft.ThemeMode.LIGHT

    nav = ft.NavigationRail(
        selected_index=0,
        label_type=ft.NavigationRailLabelType.ALL,
        min_width=100,
        min_extended_width=400,
        leading=ft.Text(APP_NAME, weight=ft.FontWeight.BOLD),
        group_alignment=-0.9,
    )

    body = ft.Column([ft.Text(f"{APP_NAME} v{APP_VERSION}")], expand=True)

    page.add(ft.Row([nav, ft.VerticalDivider(width=1), body], expand=True))

if __name__ == "__main__":
    ft.run(main)
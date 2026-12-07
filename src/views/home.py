"""Home/dashboard view for CodePeer - mentor to apprentice platform."""

import flet as ft


def home_view(page: ft.Page) -> ft.Container:
    """Return the Home dashboard screen."""
    stat_containers = [
        (
            "Total Mentors",
            "0",
            ft.Colors.BLUE_50,
            ft.Colors.BLUE_600,
        ),
        (
            "Skills Available",
            "0",
            ft.Colors.GREEN_50,
            ft.Colors.GREEN_600,
        ),
        (
            "Active Mentorships",
            "0",
            ft.Colors.ORANGE_50,
            ft.Colors.ORANGE_600,
        ),
    ]

    containers = []
    for label, value, bg_color, text_color in stat_containers:
        inner = ft.Column(
            controls=[
                ft.Text(label, size=16, weight=ft.FontWeight.BOLD),
                ft.Text(value, size=32, weight=ft.FontWeight.BOLD, color=text_color),
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        )
        containers.append(
            ft.Container(
                content=inner,
                col={"xs": 12, "sm": 6, "md": 4},
                padding=16,
                bgcolor=bg_color,
                border_radius=12,
            )
        )

    return ft.Container(
        content=ft.Column(
            controls=[
                ft.Text("Welcome to CodePeer", size=28, weight=ft.FontWeight.BOLD),
                ft.Text(
                    "Connect with peer mentors to learn coding skills together",
                    size=16,
                    color=ft.Colors.GREY_700,
                ),
                ft.Divider(height=30),
                ft.Text(
                    "Quick Summary",
                    size=20,
                    weight=ft.FontWeight.BOLD,
                ),
                ft.ResponsiveRow(
                    controls=containers,
                    run_spacing=20,
                    spacing=20,
                ),
                ft.Divider(height=30),
                ft.Text(
                    "How It Works",
                    size=20,
                    weight=ft.FontWeight.BOLD,
                ),
                ft.Column(
                    controls=[
                        ft.Row(
                            controls=[
                                ft.Container(
                                    content=ft.Text("1", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                                    bgcolor=ft.Colors.BLUE_600,
                                    border_radius=50,
                                    width=40,
                                    height=40,
                                                                    ),
                                ft.Column(
                                    controls=[
                                        ft.Text("Find a Mentor", weight=ft.FontWeight.BOLD, size=16),
                                        ft.Text(
                                            "Browse mentors by skill and find someone to help you learn",
                                            size=14,
                                            color=ft.Colors.GREY_600,
                                        ),
                                    ],
                                    spacing=2,
                                ),
                            ],
                            spacing=16,
                        ),
                        ft.Row(
                            controls=[
                                ft.Container(
                                    content=ft.Text("2", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                                    bgcolor=ft.Colors.GREEN_600,
                                    border_radius=50,
                                    width=40,
                                    height=40,
                                                                    ),
                                ft.Column(
                                    controls=[
                                        ft.Text("Send a Request", weight=ft.FontWeight.BOLD, size=16),
                                        ft.Text(
                                            "Request mentorship and track your progress",
                                            size=14,
                                            color=ft.Colors.GREY_600,
                                        ),
                                    ],
                                    spacing=2,
                                ),
                            ],
                            spacing=16,
                        ),
                        ft.Row(
                            controls=[
                                ft.Container(
                                    content=ft.Text("3", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                                    bgcolor=ft.Colors.ORANGE_600,
                                    border_radius=50,
                                    width=40,
                                    height=40,
                                                                    ),
                                ft.Column(
                                    controls=[
                                        ft.Text("Start Learning", weight=ft.FontWeight.BOLD, size=16),
                                        ft.Text(
                                            "Connect with your mentor and grow your skills",
                                            size=14,
                                            color=ft.Colors.GREY_600,
                                        ),
                                    ],
                                    spacing=2,
                                ),
                            ],
                            spacing=16,
                        ),
                    ],
                    spacing=16,
                ),
            ],
            spacing=16,
            scroll=ft.ScrollMode.AUTO,
        ),
        padding=40,
        expand=True,
    )
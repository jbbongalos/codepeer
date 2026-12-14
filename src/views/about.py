"""About view showing app name, version, team, and courses."""

from pathlib import Path

import flet as ft

from app_info import APP_NAME, APP_VERSION
from utils import design_system as _ds
from utils.design_system import (
    BLUE_50,
    BLUE_400,
    BLUE_600,
    BLUE_800,
    SPACE_MD,
    SPACE_SM,
    SPACE_XL,
    SPACE_XS,
    TEXT_ON_DARK_DIM,
    WEIGHT_BOLD,
    WEIGHT_SEMIBOLD,
    avatar,
    card,
    chip,
    dark_panel,
    eyebrow,
    logo_mark,
    mono,
    page_header,
    page_layout,
    section_title,
    text_body_medium,
    text_title_medium,
)


def _member_portrait(member, bg, fg, size=56):
    """Circular member photo when a photo file exists, else initials."""
    filename = member.get("photo")
    if filename:
        here = Path(__file__).resolve().parent
        candidates = [
            here.parent / "assets" / "team" / filename,
            here.parents[1] / "assets" / "team" / filename,
        ]
        for path in candidates:
            try:
                if path.is_file():
                    return ft.Image(
                        src=path.read_bytes(),
                        width=size,
                        height=size,
                        fit=ft.BoxFit.COVER,
                        border_radius=size / 2,
                        anti_alias=True,
                    )
            except OSError:
                continue
    return avatar(member["name"], size=size, bg=bg, fg=fg)


def about_view(page: ft.Page) -> ft.Container:
    """Return the About screen with app name, version, team, and courses."""

    # Team members. "photo" files live in assets/team/ (src/assets/team/
    # for packaged builds, assets/team/ when running from the project
    # root); members without a photo file keep the initials avatar.
    team_members = [
        {
            "name": "Jake Laurence Pontanal",
            "role": "Frontend Developer",
            "photo": "jake.jpg",
        },
        {
            "name": "Joshua Benedict Bongalos",
            "role": "Backend / Database Developer",
            "photo": "joshua.jpg",
        },
        {
            "name": "Kurt Hearick Mangente",
            "role": "Integration / Packaging Developer",
            "photo": "kurt.jpg",
        },
    ]

    # Courses
    courses = [
        {
            "code": "CCCS 106",
            "name": "Application Development and Emerging Technologies",
        },
        {
            "code": "CS 319",
            "name": "Information Assurance and Security",
        },
        {"code": "CS 3110", "name": "Software Engineering 1"},
    ]

    # Accent pairs cycled across team and course cards.
    team_accents = [
        (BLUE_50, BLUE_800),
        (BLUE_50, BLUE_600),
        (BLUE_50, BLUE_600),
    ]
    course_accents = [
        (BLUE_50, BLUE_600),
        (BLUE_50, BLUE_800),
        (BLUE_50, BLUE_600),
    ]

    stack = ["Python", "Flet", "SQLite", "bcrypt"]

    # Hero — deep ink panel with the brand mark and stack chips.
    hero_panel = dark_panel(
        ft.Column(
            controls=[
                eyebrow("// the app", color=BLUE_400),
                ft.Row(
                    controls=[
                        logo_mark(size=56, font_size=20),
                        ft.Container(width=SPACE_MD),
                        ft.Column(
                            controls=[
                                ft.Text(
                                    APP_NAME,
                                    size=28,
                                    weight=WEIGHT_BOLD,
                                    color="#FFFFFF",
                                ),
                                ft.Row(
                                    controls=[
                                        chip(
                                            f"v{APP_VERSION}",
                                            bg=BLUE_50,
                                            fg=BLUE_800,
                                        ),
                                        # expand so the tagline wraps
                                        # beside the version chip on phones
                                        mono(
                                            "student-to-student peer matching",
                                            size=11,
                                            color=TEXT_ON_DARK_DIM,
                                            expand=True,
                                        ),
                                    ],
                                    spacing=SPACE_SM,
                                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                ),
                            ],
                            spacing=SPACE_XS,
                            expand=True,
                        ),
                    ],
                    spacing=SPACE_MD,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                text_body_medium(
                    "A student-to-student peer matching platform for "
                    "collaborative coding skill development.",
                    color=TEXT_ON_DARK_DIM,
                ),
                ft.Row(
                    controls=[
                        chip(item, bg=BLUE_50, fg=BLUE_800) for item in stack
                    ],
                    spacing=SPACE_SM,
                    run_spacing=SPACE_SM,
                    wrap=True,
                ),
            ],
            spacing=SPACE_MD,
        )
    )

    # Team cards
    team_cards = []
    for i, member in enumerate(team_members):
        bg, fg = team_accents[i % len(team_accents)]
        team_cards.append(
            card(
                ft.Column(
                    controls=[
                        _member_portrait(member, bg, fg),
                        ft.Text(
                            member["name"],
                            size=16,
                            weight=WEIGHT_SEMIBOLD,
                            color=_ds.TEXT_PRIMARY,
                        ),
                        chip(member["role"], bg=bg, fg=fg),
                    ],
                    spacing=SPACE_SM,
                ),
                col={"xs": 12, "md": 4},
            )
        )

    # Course cards
    course_cards = []
    for i, course in enumerate(courses):
        bg, fg = course_accents[i % len(course_accents)]
        course_cards.append(
            card(
                ft.Column(
                    controls=[
                        chip(course["code"], bg=bg, fg=fg),
                        text_title_medium(course["name"], color=_ds.TEXT_PRIMARY),
                    ],
                    spacing=SPACE_SM,
                ),
                col={"xs": 12, "md": 6},
            )
        )

    # Team section
    team_section = ft.Column(
        controls=[
            section_title(
                "01",
                "Team members",
                "The developers who built CodePeer.",
            ),
            ft.ResponsiveRow(
                controls=team_cards,
                spacing=SPACE_MD,
                run_spacing=SPACE_MD,
            ),
        ],
        spacing=SPACE_MD,
    )

    # Courses section
    courses_section = ft.Column(
        controls=[
            section_title(
                "02",
                "Academic courses",
                "This project was developed as part of these courses.",
            ),
            ft.ResponsiveRow(
                controls=course_cards,
                spacing=SPACE_MD,
                run_spacing=SPACE_MD,
            ),
        ],
        spacing=SPACE_MD,
    )

    content = ft.Column(
        controls=[
            page_header(
                "About CodePeer",
                subtitle="Learn more about the team and technology behind the platform.",
                eyebrow_text="// about",
            ),
            hero_panel,
            team_section,
            courses_section,
        ],
        spacing=SPACE_XL,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )

    return page_layout(content, padding=SPACE_XL, page=page)

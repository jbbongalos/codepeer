"""Summary view: counts and trends over stored data."""

import logging
import sqlite3

import flet as ft

from utils.design_system import (
    BLUE_50,
    BLUE_400,
    BLUE_600,
    CORAL_DARK,
    CORAL_TINT,
    RADIUS_FULL,
    SPACE_MD,
    SPACE_SM,
    SPACE_XL,
    SPACE_XS,
    TEXT_ON_DARK_DIM,
    WEIGHT_BOLD,
    WEIGHT_SEMIBOLD,
    card,
    chip,
    dark_panel,
    eyebrow,
    is_compact,
    page_header,
    page_layout,
    progress_row,
    section_title,
    stat_card,
    status_pill,
    text_body_small,
)

logger = logging.getLogger(__name__)

try:
    from data.db import connect, create_schema
    from services.db_match_service import get_match_counts
except ImportError:
    from src.data.db import connect, create_schema
    from src.services.db_match_service import get_match_counts


def summary_view(page: ft.Page) -> ft.Container:
    """Show counts of matches by status for the current user."""
    user_id = getattr(page, "current_user_id", None)

    counts = {"Requested": 0, "Accepted": 0, "Declined": 0, "Completed": 0}
    total = 0
    try:
        conn = connect()
        create_schema(conn)
        result = get_match_counts(conn, user_id, user_id)
        conn.close()
        for k in ("Requested", "Accepted", "Declined", "Completed"):
            counts[k] = result.get(k, 0)
        total = result.get("total", 0)
    except (sqlite3.Error, OSError, PermissionError) as exc:
        logger.warning("Could not load summary data: %s", exc)

    # Status configurations, coloured with the syntax accents.
    status_configs = [
        {
            "key": "Requested",
            "label": "Requested",
            "icon": ft.Icons.HOURGLASS_TOP,
            "color": BLUE_600,
            "bg_color": BLUE_50,
            "description": "Pending match requests",
        },
        {
            "key": "Accepted",
            "label": "Accepted",
            "icon": ft.Icons.CHECK_CIRCLE,
            "color": BLUE_600,
            "bg_color": BLUE_50,
            "description": "Active mentorships",
        },
        {
            "key": "Declined",
            "label": "Declined",
            "icon": ft.Icons.CANCEL,
            "color": CORAL_DARK,
            "bg_color": CORAL_TINT,
            "description": "Declined requests",
        },
        {
            "key": "Completed",
            "label": "Completed",
            "icon": ft.Icons.TASK_ALT,
            "color": BLUE_600,
            "bg_color": BLUE_50,
            "description": "Finished mentorships",
        },
    ]

    # Status stat cards
    stat_cards = [
        stat_card(
            config["label"],
            counts[config["key"]],
            config["icon"],
            config["bg_color"],
            config["color"],
            caption=config["description"],
            col={"xs": 12, "sm": 6, "md": 3},
        )
        for config in status_configs
    ]

    # Total card — deep ink panel
    total_panel = dark_panel(
        ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        eyebrow("// total matches", color=BLUE_400),
                        ft.Container(expand=True),
                        ft.Icon(ft.Icons.ANALYTICS, size=24, color=BLUE_400),
                    ],
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                ft.Container(height=SPACE_SM),
                ft.Text(
                    str(total),
                    size=40,
                    weight=WEIGHT_BOLD,
                    color="#FFFFFF",
                ),
                ft.Text(
                    "Total matches",
                    size=14,
                    weight=WEIGHT_SEMIBOLD,
                    color="#FFFFFF",
                ),
                ft.Text(
                    "All match records",
                    size=12,
                    color=TEXT_ON_DARK_DIM,
                ),
            ],
            spacing=SPACE_XS,
        )
    )

    # Stacked segmented bar showing each status's share of the pipeline.
    segments = []
    for config in status_configs:
        value = counts[config["key"]]
        pct = (value / total * 100) if total > 0 else 0
        if pct <= 0:
            continue
        segments.append(
            ft.Container(
                expand=max(1, round(pct)),
                height=14,
                bgcolor=config["color"],
                border_radius=RADIUS_FULL,
            )
        )

    segmented_bar = ft.Container(
        content=ft.Row(controls=segments, spacing=SPACE_XS),
        width=float("inf"),
        height=14,
        bgcolor="#A3B7CA4D",
        border_radius=RADIUS_FULL,
    )

    pipeline_card = card(
        ft.Column(
            controls=[
                section_title(
                    "01",
                    "Pipeline share",
                    "How matches are distributed across statuses.",
                ),
                segmented_bar,
                ft.Row(
                    controls=[
                        status_pill(config["label"]) for config in status_configs
                    ],
                    spacing=SPACE_SM,
                    run_spacing=SPACE_SM,
                    wrap=True,
                ),
            ],
            spacing=SPACE_MD,
        )
    )

    # Progress card: one progress row per status, plus the completion insight.
    completion_rate = (counts["Completed"] / total * 100) if total > 0 else 0
    progress_card = card(
        ft.Column(
            controls=[
                section_title(
                    "02",
                    "Match progress",
                    "Track how matches move through the pipeline.",
                ),
                ft.Column(
                    controls=[
                        progress_row(
                            config["label"],
                            counts[config["key"]],
                            total,
                            config["color"],
                            config["bg_color"],
                        )
                        for config in status_configs
                    ],
                    spacing=SPACE_MD,
                ),
                # Stacked on phones: chip + sentence in one row is wider
                # than a phone-width card and the text cannot wrap
                # inside a bare Row child.
                (
                    ft.Column(
                        controls=[
                            chip(
                                f"{completion_rate:.0f}% completion rate",
                                bg=BLUE_50,
                                fg=BLUE_600,
                                icon=ft.Icons.TASK_ALT,
                            ),
                            text_body_small(
                                "Completed matches as a share of all match records."
                            ),
                        ],
                        spacing=SPACE_SM,
                    )
                    if is_compact(page)
                    else ft.Row(
                        controls=[
                            chip(
                                f"{completion_rate:.0f}% completion rate",
                                bg=BLUE_50,
                                fg=BLUE_600,
                                icon=ft.Icons.TASK_ALT,
                            ),
                            text_body_small(
                                "Completed matches as a share of all match records."
                            ),
                        ],
                        spacing=SPACE_SM,
                        run_spacing=SPACE_SM,
                    )
                ),
            ],
            spacing=SPACE_MD,
        )
    )

    # Counts table: computed values, one row per status.
    table_rows = []
    for status in ("Requested", "Accepted", "Declined", "Completed"):
        share = (counts[status] / total * 100) if total else 0.0
        table_rows.append(
            ft.DataRow(
                cells=[
                    ft.DataCell(ft.Text(status)),
                    ft.DataCell(ft.Text(str(counts[status]))),
                    ft.DataCell(ft.Text(f"{share:.1f}%")),
                ]
            )
        )

    counts_table_card = card(
        ft.Column(
            controls=[
                section_title(
                    "03",
                    "Counts by status",
                    "Computed from your stored matches.",
                ),
                ft.DataTable(
                    columns=[
                        ft.DataColumn("Status"),
                        ft.DataColumn("Count", numeric=True),
                        ft.DataColumn("Share", numeric=True),
                    ],
                    rows=table_rows,
                    show_bottom_border=True,
                ),
            ],
            spacing=SPACE_MD,
            tight=True,
        )
    )

    content = ft.Column(
        controls=[
            page_header(
                "Summary",
                subtitle="Match counts and progress by status for your account.",
                eyebrow_text="// summary",
            ),
            ft.ResponsiveRow(
                controls=stat_cards,
                spacing=SPACE_MD,
                run_spacing=SPACE_MD,
            ),
            total_panel,
            pipeline_card,
            progress_card,
            counts_table_card,
        ],
        spacing=SPACE_XL,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )

    return page_layout(content, padding=SPACE_XL, page=page)

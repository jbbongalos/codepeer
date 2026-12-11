"""Summary view: counts and trends over stored data (R7)."""

import logging
import sqlite3

import flet as ft

logger = logging.getLogger(__name__)

try:
    from data.db import connect, create_schema
    from data.repository import list_matches, match_counts
except ImportError:
    from src.data.db import connect, create_schema
    from src.data.repository import list_matches, match_counts


def summary_view(page: ft.Page) -> ft.Control:
    """Show counts of matches by status for the current user."""
    user_id = getattr(page, "current_user_id", 1)

    counts = {"Requested": 0, "Accepted": 0, "Declined": 0, "Completed": 0}
    total = 0
    try:
        conn = connect()
        create_schema(conn)
        result = match_counts(conn, user_id)
        conn.close()
        for k in ("Requested", "Accepted", "Declined", "Completed"):
            counts[k] = result.get(k, 0)
        total = result.get("total", 0)
    except (sqlite3.Error, OSError) as exc:
        logger.warning("Could not load summary data: %s", exc)

    rows = [
        ft.DataRow(cells=[ft.DataCell(ft.Text(k)), ft.DataCell(ft.Text(str(v)))])
        for k, v in counts.items()
    ]

    table = ft.DataTable(
        columns=[ft.DataColumn(ft.Text("Status")), ft.DataColumn(ft.Text("Count"))],
        rows=rows,
    )

    return ft.Column(
        [
            ft.Text("Summary", size=20, weight=ft.FontWeight.BOLD),
            ft.Text("Match counts by status"),
            table,
            ft.Text(f"Total matches: {total}"),
        ],
        spacing=12,
    )

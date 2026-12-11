"""Shared UI helpers for Flet views."""


def close_dlg(page, dlg):
    """Close a dialog and remove it from the page overlay."""
    try:
        dlg.open = False
    except Exception:
        pass
    try:
        page.overlay.remove(dlg)
    except Exception:
        pass
    page.update()


def show_snack(page, message, bgcolor=None):
    """Show a snack bar robustly across Flet versions."""
    import flet as ft
    snack = ft.SnackBar(content=ft.Text(message, color=ft.Colors.WHITE), bgcolor=bgcolor, open=True)
    page.snack_bar = snack
    try:
        page.overlay.append(snack)
    except Exception:
        pass
    page.update()
    return snack

"""CodePeer design system — "pair session" workspace.

One blue ramp, named by step (higher number = darker), plus semantic
status colours reserved for meaning (requested / accepted / declined).
Roles (text, borders, canvas) alias the ramp so a value lives in exactly
one place — change the ramp and the whole app follows.

    BLUE_50  #D1DBE4  pale tint — canvas, wells, chip fills
    BLUE_200 #A3B7CA  dim-on-dark text, hairlines, tracks
    BLUE_400 #7593AF  tertiary text, mid accents
    BLUE_600 #476F95  secondary text, prominent borders
    BLUE_800 #194A7A  darkest — headings, dark panels, primary buttons

Coral is kept only for error / declined semantics. Scores deepen with
competency: under 60 coral, 60+ BLUE_600, 80+ BLUE_800 (the mentor bar).
"""

from contextlib import contextmanager
from pathlib import Path

import flet as ft

# =============================================================================
# COLOUR — the ramp (single source of truth)
# =============================================================================

BLUE_50 = "#D1DBE4"
BLUE_200 = "#A3B7CA"
BLUE_400 = "#7593AF"
BLUE_600 = "#476F95"
BLUE_800 = "#194A7A"

WHITE = "#FFFFFF"

# Roles — components should use these names, not raw ramp steps.
CANVAS = BLUE_50  # page background
CARD = WHITE  # raised surfaces
CARD_ALT = "#FBF9F4"

TEXT_PRIMARY = BLUE_800
TEXT_SECONDARY = BLUE_600
TEXT_TERTIARY = BLUE_400
TEXT_DISABLED = BLUE_200
TEXT_ON_DARK = WHITE
TEXT_ON_DARK_DIM = BLUE_200

BORDER_SUBTLE = "#A3B7CA59"  # BLUE_200 at 35% — quiet hairlines
BORDER = BLUE_200  # default field / control outline
BORDER_STRONG = BLUE_600  # focused / emphasised outline

SHADOW_COLOR = BLUE_800

# Runtime-switchable role palette (light/dark). set_theme() mutates the
# role globals above; helpers resolve them at call time, and views refer
# to them through this module so a rebuilt view picks up the new theme.
_LIGHT_THEME = {
    "CANVAS": BLUE_50,
    "CARD": WHITE,
    "CARD_ALT": "#FBF9F4",
    "TEXT_PRIMARY": BLUE_800,
    "TEXT_SECONDARY": BLUE_600,
    "TEXT_TERTIARY": BLUE_400,
    "TEXT_DISABLED": BLUE_200,
    "BORDER_SUBTLE": "#A3B7CA59",
    "BORDER": BLUE_200,
    "BORDER_STRONG": BLUE_600,
    "SHADOW_COLOR": BLUE_800,
}

_DARK_THEME = {
    "CANVAS": "#0E1E33",
    "CARD": "#1B3352",
    "CARD_ALT": "#233E63",
    "TEXT_PRIMARY": "#F2F6FB",
    "TEXT_SECONDARY": "#C3D4E6",
    "TEXT_TERTIARY": "#93A9C2",
    "TEXT_DISABLED": "#6E86A0",
    "BORDER_SUBTLE": "#33506E59",
    "BORDER": "#33506E",
    "BORDER_STRONG": "#7593AF",
    "SHADOW_COLOR": "#050D18",
}


def set_theme(dark: bool) -> None:
    """Switch every role color to the dark or light palette."""
    palette = _DARK_THEME if dark else _LIGHT_THEME
    globals().update(palette)

# Semantic status colours (match workflow). Completed borrows the ramp;
# the other three stay traffic colours because they must read instantly.
CORAL = "#FF6B57"
CORAL_DARK = "#C0452F"
CORAL_TINT = "#FFE3DC"

STATUS_REQUESTED = "#B07D10"
STATUS_ACCEPTED = "#2E7D5B"
STATUS_DECLINED = CORAL_DARK
STATUS_COMPLETED = BLUE_600
STATUS_BG_REQUESTED = "#FBEFD2"
STATUS_BG_ACCEPTED = "#E3F2EA"
STATUS_BG_DECLINED = CORAL_TINT
STATUS_BG_COMPLETED = BLUE_50

STATUS_STYLES = {
    "Requested": (STATUS_BG_REQUESTED, STATUS_REQUESTED),
    "Accepted": (STATUS_BG_ACCEPTED, STATUS_ACCEPTED),
    "Declined": (STATUS_BG_DECLINED, STATUS_DECLINED),
    "Completed": (STATUS_BG_COMPLETED, STATUS_COMPLETED),
}

# =============================================================================
# TYPE — sans for prose, mono for labels / code / data
# =============================================================================

FONT_FAMILY = "Segoe UI, Inter, sans-serif"
FONT_MONO = "Consolas"

TEXT_DISPLAY_LARGE = 48
TEXT_DISPLAY_MEDIUM = 36
TEXT_DISPLAY_SMALL = 28
TEXT_HEADLINE_LARGE = 24
TEXT_HEADLINE_MEDIUM = 20
TEXT_HEADLINE_SMALL = 18
TEXT_TITLE_LARGE = 16
TEXT_TITLE_MEDIUM = 14
TEXT_TITLE_SMALL = 12
TEXT_BODY_LARGE = 16
TEXT_BODY_MEDIUM = 14
TEXT_BODY_SMALL = 12
TEXT_LABEL_LARGE = 14
TEXT_LABEL_MEDIUM = 12
TEXT_LABEL_SMALL = 11

WEIGHT_LIGHT = ft.FontWeight.W_300
WEIGHT_REGULAR = ft.FontWeight.W_400
WEIGHT_MEDIUM = ft.FontWeight.W_500
WEIGHT_SEMIBOLD = ft.FontWeight.W_600
WEIGHT_BOLD = ft.FontWeight.W_700

LINE_HEIGHT_TIGHT = 1.1
LINE_HEIGHT_NORMAL = 1.5

# =============================================================================
# SPACING / RADIUS / MOTION
# =============================================================================

SPACE_0 = 0
SPACE_1 = 4
SPACE_2 = 8
SPACE_3 = 12
SPACE_4 = 16
SPACE_5 = 20
SPACE_6 = 24
SPACE_7 = 28
SPACE_8 = 32
SPACE_9 = 36
SPACE_10 = 40
SPACE_12 = 48
SPACE_14 = 56
SPACE_16 = 64
SPACE_20 = 80
SPACE_24 = 96

SPACE_XS = SPACE_1
SPACE_SM = SPACE_2
SPACE_MD = SPACE_4
SPACE_LG = SPACE_6
SPACE_XL = SPACE_8
SPACE_2XL = SPACE_12

RADIUS_NONE = 0
RADIUS_XS = 8
RADIUS_SM = 10
RADIUS_MD = 14
RADIUS_LG = 20
RADIUS_XL = 28
RADIUS_FULL = 9999

DURATION_INSTANT = 0
DURATION_FAST = 100
DURATION_NORMAL = 200
DURATION_SLOW = 300
DURATION_SLOWER = 400

EASE_STANDARD = ft.AnimationCurve.EASE_IN_OUT
EASE_EMPHASIZED = ft.AnimationCurve.EASE_OUT
EASE_DECELERATE = ft.AnimationCurve.EASE_OUT
EASE_ACCELERATE = ft.AnimationCurve.EASE_IN

ANIM_FADE_IN = ft.Animation(DURATION_NORMAL, EASE_STANDARD)
ANIM_SLIDE_UP = ft.Animation(DURATION_SLOW, EASE_DECELERATE)
ANIM_SCALE = ft.Animation(DURATION_FAST, EASE_STANDARD)
ANIM_SLIDE_DOWN = ft.Animation(DURATION_NORMAL, EASE_ACCELERATE)

BP_MOBILE = 700
BP_TABLET = 900
BP_DESKTOP = 1200


# =============================================================================
# SHADOWS — offset "paper stack", not flat blur
# =============================================================================


def hard_shadow(offset=4, alpha="18"):
    """Crisp offset shadow — the card's second sheet of paper."""
    return ft.BoxShadow(
        blur_radius=0,
        spread_radius=0,
        offset=ft.Offset(offset, offset),
        color=SHADOW_COLOR + alpha,
    )


def soft_shadow():
    """Gentle lift for resting cards."""
    return ft.BoxShadow(
        blur_radius=18,
        spread_radius=-6,
        offset=ft.Offset(0, 6),
        color=SHADOW_COLOR + "14",
    )


def elevation_1():
    return soft_shadow()


def elevation_2():
    return soft_shadow()


def elevation_3():
    return hard_shadow(6, "26")


def elevation_4():
    return hard_shadow(8, "26")


def deep_gradient():
    return ft.LinearGradient(
        colors=[BLUE_800, BLUE_600],
        begin=ft.Alignment(-1, -1),
        end=ft.Alignment(1, 1),
    )


def accent_gradient():
    return ft.LinearGradient(
        colors=["#A3B7CA", "#D1DBE4"],
        begin=ft.Alignment(-1, -1),
        end=ft.Alignment(1, 1),
    )


# =============================================================================
# TEXT HELPERS
# =============================================================================


def eyebrow(text, color=BLUE_600):
    """Mono uppercase kicker, e.g. ``// SKILL GAPS``."""
    return ft.Text(
        text.upper(),
        style=ft.TextStyle(
            size=10,
            weight=WEIGHT_BOLD,
            color=color,
            font_family=FONT_MONO,
            letter_spacing=1.4,
        ),
    )


def mono(text, size=12, color=None, weight=WEIGHT_MEDIUM, **kw):
    color = color or TEXT_TERTIARY
    return ft.Text(
        text,
        size=size,
        weight=weight,
        color=color,
        font_family=FONT_MONO,
        **kw,
    )


def text_headline_large(text, color=None):
    return ft.Text(
        text, size=TEXT_HEADLINE_LARGE, weight=WEIGHT_BOLD,
        color=color or TEXT_PRIMARY,
    )


def text_headline_medium(text, color=None):
    return ft.Text(
        text, size=TEXT_HEADLINE_MEDIUM, weight=WEIGHT_SEMIBOLD,
        color=color or TEXT_PRIMARY,
    )


def text_headline_small(text, color=None):
    return ft.Text(
        text, size=TEXT_HEADLINE_SMALL, weight=WEIGHT_SEMIBOLD,
        color=color or TEXT_PRIMARY,
    )


def text_title_large(text, color=None):
    return ft.Text(
        text, size=TEXT_TITLE_LARGE, weight=WEIGHT_SEMIBOLD,
        color=color or TEXT_PRIMARY,
    )


def text_title_medium(text, color=None):
    return ft.Text(
        text, size=TEXT_TITLE_MEDIUM, weight=WEIGHT_MEDIUM,
        color=color or TEXT_SECONDARY,
    )


def text_body_medium(text, color=None):
    # Line height belongs in TextStyle; Text(height=) is a pixel height.
    color = color or TEXT_SECONDARY
    return ft.Text(
        text,
        style=ft.TextStyle(
            size=TEXT_BODY_MEDIUM,
            weight=WEIGHT_REGULAR,
            color=color,
            height=LINE_HEIGHT_NORMAL,
        ),
    )


def text_body_small(text, color=None):
    color = color or TEXT_TERTIARY
    return ft.Text(
        text,
        style=ft.TextStyle(
            size=TEXT_BODY_SMALL,
            weight=WEIGHT_REGULAR,
            color=color,
            height=LINE_HEIGHT_NORMAL,
        ),
    )


def text_display_small(text, color=None):
    return ft.Text(
        text, size=TEXT_DISPLAY_SMALL, weight=WEIGHT_BOLD,
        color=color or TEXT_PRIMARY,
    )


def text_mono(text, size=TEXT_BODY_SMALL, color=None):
    return mono(text, size=size, color=color or TEXT_SECONDARY)


# =============================================================================
# SURFACES
# =============================================================================


def is_compact(page, breakpoint=BP_MOBILE):
    """True when the window is phone-width (the APK case).

    The combined project guide only requires "phone width" screenshots —
    it names no fixed dp size — so layouts must shrink/wrap to whatever
    width the device reports, not to one hard-coded size. Views call
    this once at build time (and the shell rebuilds on resize across
    the breakpoint) to stack controls that are rows on desktop.
    """
    width = getattr(page, "width", None) if page is not None else None
    return width is not None and width < breakpoint


def clamp_width(page, width, inset=80):
    """Shrink a fixed desktop width so it fits the current window.

    ``inset`` reserves the window chrome around the control (page
    padding or a dialog's side margins). Returns ``width`` unchanged
    when the window width is unknown or already wide enough.
    """
    win = getattr(page, "width", None) if page is not None else None
    if win is None:
        return width
    return max(0, min(width, int(win) - inset))


def page_layout(content, padding=SPACE_XL, page=None):
    """Page container on the warm paper canvas.

    On phone widths the desktop 32px page padding (plus 24px card
    padding inside it) leaves too little room and pushes fixed-width
    rows off the right edge, so compact layouts drop to 16px.
    """
    if page is not None and is_compact(page):
        padding = min(padding, SPACE_MD)
    return ft.Container(content=content, padding=padding, expand=True)


def card(
    content,
    padding=SPACE_LG,
    bgcolor=None,
    expand=False,
    on_click=None,
    col=None,
    border_color=None,
):
    """Raised card surface: hairline border + soft lift, rounded like sheet."""
    bgcolor = bgcolor or CARD
    border_color = border_color or BORDER_SUBTLE
    return ft.Container(
        content=content,
        padding=padding,
        bgcolor=bgcolor,
        border=ft.Border.all(1, border_color),
        border_radius=RADIUS_LG,
        shadow=soft_shadow(),
        expand=True if expand else None,
        col=col,
        on_click=on_click,
        ink=True if on_click else None,
        animate=ANIM_FADE_IN,
    )


def dark_panel(content, padding=SPACE_XL, expand=False, radius=RADIUS_XL):
    """Deep-ink gradient panel — hero bands, forms that need contrast."""
    return ft.Container(
        content=content,
        padding=padding,
        gradient=deep_gradient(),
        border=ft.Border.all(1, "#7593AF66"),
        border_radius=radius,
        shadow=hard_shadow(5, "24"),
        expand=True if expand else None,
    )


def get_card_style(elevated=False, bordered=True):
    """Legacy card style dict (kept for any un-rewritten callers)."""
    style = {"border_radius": RADIUS_LG, "padding": SPACE_LG}
    if elevated:
        style["shadow"] = soft_shadow()
    if bordered:
        style["border"] = ft.Border.all(1, BORDER_SUBTLE)
    return style


def icon_box(icon, bg, fg, size=44, icon_size=22, radius=RADIUS_MD):
    return ft.Container(
        content=ft.Icon(icon, size=icon_size, color=fg),
        width=size,
        height=size,
        bgcolor=bg,
        border_radius=radius,
        alignment=ft.Alignment(0, 0),
    )


_ICON_DATA = None  # None=not loaded yet, False=missing, bytes=image data


def _load_icon_data():
    """Load the app icon PNG bytes once (packaged or dev asset location)."""
    global _ICON_DATA
    if _ICON_DATA is not None:
        return _ICON_DATA
    here = Path(__file__).resolve().parent
    for candidate in (
        here.parent / "assets" / "icon.png",
        here.parents[1] / "assets" / "icon.png",
    ):
        try:
            if candidate.is_file():
                _ICON_DATA = candidate.read_bytes()
                return _ICON_DATA
        except OSError:
            continue
    _ICON_DATA = False
    return _ICON_DATA


def logo_mark(size=44, font_size=15):
    """Brand tile used in the sidebar, auth, and about hero.

    Shows the app icon image when present; falls back to the drawn
    </> tile when the icon file is missing.
    """
    data = _load_icon_data()
    if data:
        return ft.Image(
            src=data,
            width=size,
            height=size,
            fit=ft.BoxFit.COVER,
            border_radius=RADIUS_MD,
            anti_alias=True,
        )
    return ft.Container(
        content=ft.Text(
            "</>",
            size=font_size,
            weight=WEIGHT_BOLD,
            color="#194A7A",
            font_family=FONT_MONO,
        ),
        width=size,
        height=size,
        gradient=accent_gradient(),
        border_radius=RADIUS_MD,
        alignment=ft.Alignment(0, 0),
    )


def divider(color=BORDER_SUBTLE, height=1):
    return ft.Container(height=height, bgcolor=color)


# =============================================================================
# PAGE SCAFFOLDING
# =============================================================================


def page_header(title, subtitle=None, eyebrow_text=None, trailing=None):
    """Editor-style page heading: mono kicker, big title, muted subtitle."""
    controls = []
    if eyebrow_text:
        controls.append(eyebrow(eyebrow_text))
        controls.append(ft.Container(height=SPACE_SM))
    controls.append(
        ft.Text(
            title,
            style=ft.TextStyle(
                size=30,
                weight=WEIGHT_BOLD,
                color=TEXT_PRIMARY,
                height=LINE_HEIGHT_TIGHT,
            ),
        )
    )
    if subtitle:
        controls.append(ft.Container(height=SPACE_SM))
        controls.append(text_body_medium(subtitle, color=TEXT_TERTIARY))
    left = ft.Column(controls=controls, spacing=0, expand=True)
    row_controls = [left]
    if trailing is not None:
        row_controls.append(trailing)
    return ft.Row(
        controls=row_controls,
        vertical_alignment=ft.CrossAxisAlignment.START,
        spacing=SPACE_MD,
    )


def section_title(number, title, subtitle=None, dark=False):
    """Numbered section heading, e.g. a pill ``01`` + title stack."""
    num_color = "#FFFFFF" if dark else BLUE_800
    title_color = "#FFFFFF" if dark else TEXT_PRIMARY
    sub_color = TEXT_ON_DARK_DIM if dark else TEXT_TERTIARY
    col_controls = [text_title_large(title, color=title_color)]
    if subtitle:
        col_controls.append(
            ft.Text(subtitle, size=12, color=sub_color)
        )
    return ft.Row(
        controls=[
            ft.Container(
                content=ft.Text(
                    number,
                    size=12,
                    weight=WEIGHT_BOLD,
                    color=num_color,
                    font_family=FONT_MONO,
                ),
                bgcolor=BLUE_400,
                border_radius=RADIUS_SM,
                padding=ft.Padding(SPACE_SM, SPACE_XS, SPACE_SM, SPACE_XS),
            ),
            ft.Column(controls=col_controls, spacing=2, expand=True),
        ],
        spacing=SPACE_MD,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )


def stat_card(label, value, icon, bg, fg, caption=None, col=None):
    """Dashboard stat: accent icon tile, big numeral, mono label."""
    col_controls = [
        ft.Row(
            controls=[
                icon_box(icon, bg, fg),
                ft.Container(expand=True),
                mono("LIVE", size=9, color=TEXT_TERTIARY),
            ]
        ),
        ft.Container(height=SPACE_MD),
        ft.Text(
            str(value), size=34, weight=WEIGHT_BOLD, color=TEXT_PRIMARY
        ),
        ft.Text(
            label.upper(),
            size=11,
            weight=WEIGHT_BOLD,
            color=TEXT_TERTIARY,
            font_family=FONT_MONO,
        ),
    ]
    if caption:
        col_controls.append(
            ft.Text(caption, size=12, color=TEXT_TERTIARY)
        )
    return card(
        ft.Column(controls=col_controls, spacing=SPACE_XS),
        col=col,
    )


# =============================================================================
# CHIPS / BADGES / AVATARS / SCORES
# =============================================================================


def chip(label, bg=BLUE_50, fg=BLUE_800, icon=None):
    row_controls = []
    if icon is not None:
        row_controls.append(ft.Icon(icon, size=13, color=fg))
    row_controls.append(
        ft.Text(
            label,
            size=11,
            weight=WEIGHT_SEMIBOLD,
            color=fg,
            font_family=FONT_MONO,
        )
    )
    return ft.Container(
        content=ft.Row(
            controls=row_controls,
            spacing=SPACE_XS,
            tight=True,
        ),
        bgcolor=bg,
        border_radius=RADIUS_FULL,
        padding=ft.Padding(10, 5, 10, 5),
    )


def status_pill(status):
    bg, fg = STATUS_STYLES.get(status, (BLUE_200, TEXT_TERTIARY))
    return ft.Container(
        content=ft.Row(
            controls=[
                ft.Container(
                    width=7,
                    height=7,
                    bgcolor=fg,
                    border_radius=RADIUS_FULL,
                ),
                ft.Text(
                    status.upper(),
                    size=10,
                    weight=WEIGHT_BOLD,
                    color=fg,
                    font_family=FONT_MONO,
                ),
            ],
            spacing=6,
            tight=True,
        ),
        bgcolor=bg,
        border_radius=RADIUS_FULL,
        padding=ft.Padding(10, 5, 10, 5),
    )


def initials(name):
    parts = [p for p in (name or "?").strip().split() if p]
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def avatar(name, size=44, bg=BLUE_50, fg=BLUE_800):
    return ft.Container(
        content=ft.Text(
            initials(name),
            size=max(11, int(size * 0.34)),
            weight=WEIGHT_BOLD,
            color=fg,
            font_family=FONT_MONO,
        ),
        width=size,
        height=size,
        bgcolor=bg,
        border_radius=RADIUS_FULL,
        alignment=ft.Alignment(0, 0),
    )


def score_color(score):
    """Competency deepens with score: weak coral, developing BLUE_600,
    mentor-ready (80+, the matching bar) BLUE_800."""
    if score >= 80:
        return BLUE_800
    if score >= 60:
        return BLUE_600
    return CORAL_DARK


def score_bg(score):
    if score >= 80:
        return BLUE_50
    if score >= 60:
        return BLUE_200
    return CORAL_TINT


def score_badge(score):
    return ft.Container(
        content=ft.Text(
            str(score),
            size=14,
            weight=WEIGHT_BOLD,
            color=score_color(score),
            font_family=FONT_MONO,
        ),
        bgcolor=score_bg(score),
        border_radius=RADIUS_SM,
        padding=ft.Padding(10, 5, 10, 5),
    )


def score_bar(score, height=10):
    """Score track: native ProgressBar (Stack %-widths break in Rows)."""
    pct = max(0, min(100, score))
    return ft.ProgressBar(
        value=pct / 100,
        bar_height=height,
        color=score_color(score),
        bgcolor="#A3B7CA59",
        border_radius=RADIUS_FULL,
        expand=True,
    )


def progress_row(label, value, total, bar_color, track_bg):
    """Label + bar + ``n · p%`` row used by the summary pipeline."""
    pct = (value / total * 100) if total > 0 else 0
    return ft.Row(
        controls=[
            ft.Text(
                label,
                size=13,
                weight=WEIGHT_SEMIBOLD,
                color=TEXT_SECONDARY,
                width=110,
            ),
            ft.ProgressBar(
                value=pct / 100,
                bar_height=10,
                color=bar_color,
                bgcolor=track_bg,
                border_radius=RADIUS_FULL,
                expand=True,
            ),
            mono(
                f"{value} · {pct:.0f}%",
                size=12,
                color=TEXT_TERTIARY,
                weight=WEIGHT_SEMIBOLD,
            ),
        ],
        spacing=SPACE_MD,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )


def stepper(status, compact=False):
    """Requested → Accepted → Completed dots; Declined is a dead end.

    Compact (phone) cards have ~120px for this row next to the avatars
    and status pill, so labels shorten and connectors narrow instead
    of clipping at the card edge.
    """
    if status == "Declined":
        return chip(
            "DECLINED — NO FURTHER STEPS",
            bg=CORAL_TINT,
            fg=CORAL_DARK,
            icon=ft.Icons.CANCEL,
        )
    steps = (
        ["Req", "Acc", "Done"]
        if compact
        else ["Requested", "Accepted", "Completed"]
    )
    current = steps.index(status) if status in steps else 0
    controls = []
    for i, label in enumerate(steps):
        reached = i <= current
        controls.append(
            ft.Column(
                controls=[
                    ft.Container(
                        width=14,
                        height=14,
                        bgcolor=BLUE_600 if reached else CANVAS,
                        border=ft.Border.all(
                            1.5, BLUE_600 if reached else BLUE_400
                        ),
                        border_radius=RADIUS_FULL,
                    ),
                    ft.Text(
                        label.upper(),
                        size=8,
                        weight=WEIGHT_BOLD,
                        color=BLUE_800 if reached else TEXT_TERTIARY,
                        font_family=FONT_MONO,
                    ),
                ],
                spacing=3,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            )
        )
        if i < len(steps) - 1:
            controls.append(
                ft.Container(
                    width=14 if compact else 30,
                    height=2,
                    bgcolor=BLUE_600 if i < current else BORDER_SUBTLE,
                    border_radius=RADIUS_FULL,
                    margin=ft.Margin(0, 0, 0, 14),
                )
            )
    return ft.Row(controls=controls, spacing=6, tight=True)


def icon_status(status, size=20):
    icons = {
        "Requested": ft.Icons.HOURGLASS_TOP,
        "Accepted": ft.Icons.CHECK_CIRCLE,
        "Declined": ft.Icons.CANCEL,
        "Completed": ft.Icons.TASK_ALT,
    }
    colors = {
        "Requested": STATUS_REQUESTED,
        "Accepted": STATUS_ACCEPTED,
        "Declined": STATUS_DECLINED,
        "Completed": STATUS_COMPLETED,
    }
    return ft.Icon(
        icons.get(status, ft.Icons.HELP),
        size=size,
        color=colors.get(status, TEXT_TERTIARY),
    )


# =============================================================================
# BUTTONS
# =============================================================================
# NOTE on `expand=True if expand else None` in the helpers below (and in
# card/dark_panel/code_window above): serializing expand=False makes the
# Dart side wrap the control in Expanded(flex: 0) whenever its parent Row
# sets host_expanded — including wrap=True Rows, which render a Wrap, not
# a Flex. Expanded under Wrap throws "Incorrect use of ParentDataWidget"
# and the control renders as a grey ErrorWidget box. Omitting the
# property when falsy avoids the wrapper; Flex parents lay the control
# out at intrinsic size either way.


def primary_button(
    text, icon=None, on_click=None, width=None, height=50, expand=False
):
    """Ink pill — the main action of any panel."""
    return ft.ElevatedButton(
        text,
        icon=icon,
        on_click=on_click,
        width=width,
        height=height,
        expand=True if expand else None,
        style=ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=RADIUS_FULL),
            bgcolor={"": BLUE_800, "hovered": BLUE_400},
            color="#FFFFFF",
            elevation={"": 2, "hovered": 4},
            overlay_color=BLUE_400 + "33",
            text_style=ft.TextStyle(
                size=TEXT_LABEL_LARGE, weight=WEIGHT_SEMIBOLD
            ),
        ),
    )


def accent_button(
    text, icon=None, on_click=None, width=None, height=50, expand=False
):
    """Teal pill for use on ink panels."""
    return ft.ElevatedButton(
        text,
        icon=icon,
        on_click=on_click,
        width=width,
        height=height,
        expand=True if expand else None,
        style=ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=RADIUS_FULL),
            bgcolor={"": "#D1DBE4", "hovered": "#FFFFFF"},
            color=BLUE_800,
            elevation={"": 2, "hovered": 4},
            overlay_color="#194A7A33",
            text_style=ft.TextStyle(
                size=TEXT_LABEL_LARGE, weight=WEIGHT_BOLD
            ),
        ),
    )


def secondary_button(
    text, icon=None, on_click=None, width=None, height=50, expand=False
):
    """Paper pill with an ink outline."""
    return ft.ElevatedButton(
        text,
        icon=icon,
        on_click=on_click,
        width=width,
        height=height,
        expand=True if expand else None,
        style=ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=RADIUS_FULL),
            side={
                "": ft.BorderSide(1.5, "#476F95"),
                "hovered": ft.BorderSide(1.5, "#194A7A"),
            },
            bgcolor={"": CARD, "hovered": BLUE_50},
            color=BLUE_800,
            elevation=0,
            text_style=ft.TextStyle(
                size=TEXT_LABEL_LARGE, weight=WEIGHT_SEMIBOLD
            ),
        ),
    )


def text_button(text, on_click=None, color=BLUE_600):
    return ft.TextButton(
        text,
        on_click=on_click,
        style=ft.ButtonStyle(
            color=color,
            text_style=ft.TextStyle(
                size=13, weight=WEIGHT_SEMIBOLD
            ),
        ),
    )


# =============================================================================
# INPUTS
# =============================================================================


def get_input_style(width=None, filled=True):
    return {
        "width": width,
        "filled": filled,
        "bgcolor": CARD if filled else None,
        "border_color": BORDER,
        "focused_border_color": BLUE_600,
        "border_radius": RADIUS_MD,
        "border_width": 1.5,
        "focused_border_width": 2,
        "content_padding": ft.Padding(
            SPACE_MD, SPACE_MD, SPACE_MD, SPACE_MD
        ),
        "text_size": TEXT_BODY_MEDIUM,
        "color": TEXT_PRIMARY,
        "label_style": ft.TextStyle(
            size=11,
            color=TEXT_TERTIARY,
            weight=WEIGHT_BOLD,
            font_family=FONT_MONO,
        ),
        "hint_style": ft.TextStyle(
            size=TEXT_BODY_MEDIUM,
            color=TEXT_TERTIARY,
            weight=WEIGHT_REGULAR,
        ),
        "cursor_color": BLUE_600,
        "selection_color": BLUE_50,
    }


def create_text_field(label, hint_text=None, width=None, prefix_icon=None, **kw):
    style = get_input_style(width=width)
    style.update(kw)
    return ft.TextField(
        label=label,
        hint_text=hint_text,
        prefix_icon=prefix_icon,
        **style,
    )


def create_dropdown(label, hint_text=None, width=None, options=None, **kw):
    # Flutter hides the hint behind the floating label until focus, which
    # reads as "blank field". Fold the label into the hint so the
    # initial text is always visible (even on ink).
    if label and hint_text:
        effective_hint = f"{label} — {hint_text}"
    else:
        effective_hint = hint_text or label
    return ft.Dropdown(
        label=None,
        hint_text=effective_hint,
        width=width,
        options=options or [],
        filled=True,
        # Themed fill (was hardcoded white, which made the light
        # dark-mode text invisible on the field).
        fill_color=CARD,
        bgcolor=CARD,
        border_color=BORDER,
        focused_border_color=BLUE_600,
        border_radius=RADIUS_MD,
        border_width=1.5,
        focused_border_width=2,
        content_padding=ft.Padding(
            SPACE_MD, SPACE_MD, SPACE_MD, SPACE_MD
        ),
        text_size=TEXT_BODY_MEDIUM,
        color=TEXT_PRIMARY,
        text_style=ft.TextStyle(
            size=TEXT_BODY_MEDIUM,
            color=TEXT_PRIMARY,
            weight=WEIGHT_MEDIUM,
        ),
        hint_style=ft.TextStyle(
            size=TEXT_BODY_MEDIUM,
            color=TEXT_TERTIARY,
            weight=WEIGHT_MEDIUM,
        ),
        label_style=ft.TextStyle(
            size=11,
            color=TEXT_TERTIARY,
            weight=WEIGHT_BOLD,
            font_family=FONT_MONO,
        ),
        **kw,
    )


# =============================================================================
# CODE WINDOW — the signature CodePeer motif
# =============================================================================


def code_window(title, lines, width=None, expand=False):
    """Mini editor window. ``lines`` = list of [(text, colour), ...]."""
    dots = ft.Row(
        controls=[
            ft.Container(
                width=10,
                height=10,
                bgcolor=c,
                border_radius=RADIUS_FULL,
            )
            for c in ("#D1DBE4", "#A3B7CA", "#7593AF")
        ],
        spacing=6,
        tight=True,
    )
    header = ft.Row(
        controls=[
            dots,
            ft.Container(width=SPACE_SM),
            mono(title, size=11, color=TEXT_ON_DARK_DIM),
            ft.Container(expand=True),
            mono("utf-8 · py", size=9, color="#7593AF"),
        ],
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )
    body_rows = []
    for i, segments in enumerate(lines, start=1):
        body_rows.append(
            ft.Row(
                controls=[
                    ft.Text(
                        str(i),
                        size=10,
                        color="#7593AF",
                        font_family=FONT_MONO,
                        width=20,
                    ),
                    ft.Row(
                        controls=[
                            ft.Text(
                                text,
                                size=12,
                                color=color,
                                font_family=FONT_MONO,
                            )
                            for text, color in segments
                        ],
                        spacing=0,
                        tight=True,
                    ),
                ],
                spacing=SPACE_SM,
                tight=True,
            )
        )
    return ft.Container(
        content=ft.Column(
            controls=[
                header,
                ft.Container(height=SPACE_SM),
                divider(color="#7593AF33"),
                ft.Container(height=SPACE_SM),
                ft.Column(controls=body_rows, spacing=5),
            ],
            spacing=0,
        ),
        padding=ft.Padding(SPACE_LG, SPACE_MD, SPACE_LG, SPACE_MD),
        bgcolor=BLUE_800,
        border=ft.Border.all(1, "#7593AF55"),
        border_radius=RADIUS_LG,
        shadow=hard_shadow(5, "40"),
        width=width,
        expand=True if expand else None,
    )


# Syntax colours for code_window lines
CODE_KEYWORD = "#A3B7CA"
CODE_STRING = "#D1DBE4"
CODE_FN = "#FFFFFF"
CODE_COMMENT = "#8AA5BD"
CODE_PLAIN = "#EAF0F5"
CODE_ACCENT = "#7593AF"


# =============================================================================
# FEEDBACK / DIALOGS / EMPTY STATES
# =============================================================================


def get_snackbar_style(message, color=BLUE_800):
    return ft.SnackBar(
        content=ft.Text(
            message,
            color="#FFFFFF",
            size=TEXT_BODY_MEDIUM,
            weight=WEIGHT_MEDIUM,
        ),
        bgcolor=color,
        behavior=ft.SnackBarBehavior.FLOATING,
        shape=ft.RoundedRectangleBorder(radius=RADIUS_MD),
        padding=ft.Padding(SPACE_LG, SPACE_MD, SPACE_LG, SPACE_MD),
        margin=ft.Margin(SPACE_LG, 0, SPACE_LG, SPACE_LG),
        duration=4000,
    )


def get_dialog_style(title, content, actions, width=440, page=None):
    # A fixed 440px content width overflows a phone screen (the dialog
    # itself is inset from both edges), so clamp to the window when the
    # caller passes its page. Fields inside dialogs should likewise be
    # sized with clamp_width(page, ...) at their call sites.
    width = clamp_width(page, width)
    return ft.AlertDialog(
        title=ft.Text(
            title,
            size=TEXT_HEADLINE_SMALL,
            weight=WEIGHT_BOLD,
            color=TEXT_PRIMARY,
        ),
        content=ft.Container(
            content=content,
            width=width,
            padding=ft.Padding(0, SPACE_MD, 0, 0),
        ),
        actions=actions,
        actions_alignment=ft.MainAxisAlignment.END,
        shape=ft.RoundedRectangleBorder(radius=RADIUS_LG),
        bgcolor=CARD,
        modal=True,
    )


def empty_state(icon, title, message, action=None):
    controls = [
        ft.Container(
            content=ft.Icon(icon, size=40, color=BLUE_600),
            width=80,
            height=80,
            bgcolor=BLUE_50,
            border_radius=RADIUS_FULL,
            alignment=ft.Alignment(0, 0),
            margin=ft.Margin(0, 0, 0, SPACE_MD),
        ),
        ft.Text(
            title,
            size=TEXT_HEADLINE_SMALL,
            weight=WEIGHT_BOLD,
            color=TEXT_PRIMARY,
        ),
        ft.Text(
            message,
            size=TEXT_BODY_MEDIUM,
            color=TEXT_TERTIARY,
            text_align=ft.TextAlign.CENTER,
        ),
    ]
    if action:
        controls.append(ft.Container(height=SPACE_MD))
        controls.append(action)
    return ft.Column(
        controls=controls,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        alignment=ft.MainAxisAlignment.CENTER,
        spacing=SPACE_SM,
    )


def loading_indicator(size=24, color=BLUE_600):
    """Small spinner shown while a synchronous action is running."""
    return ft.ProgressRing(
        width=size, height=size, stroke_width=3, color=color
    )


@contextmanager
def busy_state(page, button=None, indicator=None):
    """Disable an action and show its spinner for one synchronous handler.

    Usage:
        with busy_state(page, save_button, save_busy):
            do_work()

    Restores both controls (and repaints) even when the block returns
    early or raises, so a button can never be left stuck disabled.
    """
    if button is not None:
        button.disabled = True
    if indicator is not None:
        indicator.visible = True
    page.update()
    try:
        yield
    finally:
        if button is not None:
            button.disabled = False
        if indicator is not None:
            indicator.visible = False
        page.update()


def switch_to(page, index):
    """Ask the shell (main.py) to show view ``index``; safe fallback."""
    fn = getattr(page, "switch_view", None)
    if callable(fn):
        fn(index)
        return
    try:
        page.go(f"/{index}")
    except Exception:  # noqa: BLE001, S110 — navigation is best-effort
        pass


# Legacy icon helpers
def icon_primary(icon, size=24):
    return ft.Icon(icon, size=size, color=BLUE_600)


def icon_secondary(icon, size=24):
    return ft.Icon(icon, size=size, color=TEXT_TERTIARY)


def section_container(controls, spacing=SPACE_LG, expand=False):
    return ft.Column(
        controls=controls,
        spacing=spacing,
        expand=True if expand else None,
        scroll=ft.ScrollMode.AUTO,
    )


def card_list(cards, spacing=SPACE_MD):
    return ft.Column(
        controls=cards, spacing=spacing, scroll=ft.ScrollMode.AUTO
    )


def responsive_grid(controls, spacing=SPACE_MD, run_spacing=SPACE_MD):
    return ft.ResponsiveRow(
        controls=controls, spacing=spacing, run_spacing=run_spacing
    )

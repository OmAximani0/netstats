"""Visual theme and reusable ManimGL components for the NetStats explainer."""

from typing import List, Optional

from manimlib import (
    DOWN,
    LEFT,
    ORIGIN,
    RIGHT,
    UP,
    Circle,
    DashedLine,
    RoundedRectangle,
    Text,
    VGroup,
)

# Color palette aligned with the NetStats dark dashboard
BG_COLOR = "#0F172A"
PANEL_FILL = "#1E293B"
PANEL_DARK = "#0B1220"
BORDER_MUTED = "#334155"
TEXT_PRIMARY = "#F8FAFC"
TEXT_SECONDARY = "#94A3B8"
TEXT_MUTED = "#64748B"

COLOR_RX = "#38BDF8"       # Sky / Cyan for incoming traffic
COLOR_TX = "#A78BFA"       # Violet for outgoing traffic
COLOR_KERNEL = "#22C55E"   # Emerald green for Linux kernel core
COLOR_USER = "#3B82F6"     # Blue for user space
COLOR_BRIDGE = "#F59E0B"   # Amber for /dev/netstats bridge & timer
COLOR_ALERT = "#F43F5E"    # Rose for warnings / race conditions

COLOR_TCP = "#34D399"      # Emerald
COLOR_UDP = "#60A5FA"      # Blue
COLOR_ICMP = "#FB923C"     # Orange
COLOR_OTHER = "#94A3B8"    # Slate

FONT_SANS = "DejaVu Sans"
FONT_MONO = "DejaVu Sans Mono"

PROTO_COLORS = {
    "TCP": COLOR_TCP,
    "UDP": COLOR_UDP,
    "ICMP": COLOR_ICMP,
    "OTHER": COLOR_OTHER,
}


def make_header(chapter: str, title: str, subtitle: str = "") -> VGroup:
    """Create a consistent chapter header pinned near the top of the frame."""
    tag = Text(chapter.upper(), font=FONT_SANS, font_size=18, color=COLOR_RX, weight="BOLD")
    heading = Text(title, font=FONT_SANS, font_size=34, color=TEXT_PRIMARY, weight="BOLD")
    parts = [tag, heading]
    if subtitle:
        sub = Text(subtitle, font=FONT_SANS, font_size=20, color=TEXT_SECONDARY)
        parts.append(sub)
    group = VGroup(*parts).arrange(DOWN, buff=0.10)
    group.to_edge(UP, buff=0.30)
    return group


def make_callout(message: str, accent_color: str = COLOR_RX, width: float = 12.2) -> VGroup:
    """Create a layman-friendly caption banner anchored at the bottom of the frame."""
    box = RoundedRectangle(
        width=width,
        height=0.72,
        corner_radius=0.14,
        fill_color=PANEL_FILL,
        fill_opacity=0.95,
        stroke_color=accent_color,
        stroke_width=2.0,
    )
    label = Text(message, font=FONT_SANS, font_size=20, color=TEXT_PRIMARY)
    if label.get_width() > width - 0.5:
        label.scale_to_fit_width(width - 0.5)
    label.move_to(box.get_center())
    group = VGroup(box, label)
    group.to_edge(DOWN, buff=0.28)
    return group


def make_box(
    title: str,
    subtitle: str = "",
    width: float = 3.2,
    height: float = 1.25,
    stroke_color: str = BORDER_MUTED,
    fill_color: str = PANEL_FILL,
    title_color: str = TEXT_PRIMARY,
    title_size: int = 22,
    subtitle_size: int = 16,
    mono_subtitle: bool = False,
) -> VGroup:
    """Create a clean rounded card with a title and optional subtitle."""
    rect = RoundedRectangle(
        width=width,
        height=height,
        corner_radius=0.16,
        fill_color=fill_color,
        fill_opacity=0.95,
        stroke_color=stroke_color,
        stroke_width=2.4,
    )
    title_mob = Text(title, font=FONT_SANS, font_size=title_size, color=title_color, weight="BOLD")
    if title_mob.get_width() > width - 0.35:
        title_mob.scale_to_fit_width(width - 0.35)

    if subtitle:
        sub_font = FONT_MONO if mono_subtitle else FONT_SANS
        sub_mob = Text(subtitle, font=sub_font, font_size=subtitle_size, color=TEXT_SECONDARY)
        if sub_mob.get_width() > width - 0.35:
            sub_mob.scale_to_fit_width(width - 0.35)
        text_group = VGroup(title_mob, sub_mob).arrange(DOWN, buff=0.10)
    else:
        text_group = VGroup(title_mob)

    text_group.move_to(rect.get_center())
    return VGroup(rect, text_group)


def make_packet(proto: str, size_label: str) -> VGroup:
    """Create a color-coded IPv4 packet badge."""
    color = PROTO_COLORS.get(proto.upper(), COLOR_OTHER)
    pill = RoundedRectangle(
        width=1.45,
        height=0.52,
        corner_radius=0.22,
        fill_color=PANEL_DARK,
        fill_opacity=0.98,
        stroke_color=color,
        stroke_width=2.5,
    )
    dot = Circle(radius=0.08, fill_color=color, fill_opacity=1.0, stroke_width=0)
    txt = Text(f"{proto} {size_label}", font=FONT_MONO, font_size=14, color=TEXT_PRIMARY)
    inner = VGroup(dot, txt).arrange(RIGHT, buff=0.10)
    if inner.get_width() > pill.get_width() - 0.20:
        inner.scale_to_fit_width(pill.get_width() - 0.20)
    inner.move_to(pill.get_center())
    return VGroup(pill, inner)


def make_code_card(
    title: str,
    lines: List[str],
    width: float = 4.9,
    accent_color: str = COLOR_BRIDGE,
    font_size: int = 15,
) -> VGroup:
    """Create a dark monospace card displaying C structs, formulas, or IOCTL calls."""
    line_mobs = [
        Text(line, font=FONT_MONO, font_size=font_size, color=TEXT_PRIMARY)
        for line in lines
    ]
    body = VGroup(*line_mobs).arrange(DOWN, aligned_edge=LEFT, buff=0.11)
    if body.get_width() > width - 0.5:
        body.scale_to_fit_width(width - 0.5)

    header_mob = Text(title, font=FONT_MONO, font_size=16, color=accent_color, weight="BOLD")
    if header_mob.get_width() > width - 0.5:
        header_mob.scale_to_fit_width(width - 0.5)

    content = VGroup(header_mob, body).arrange(DOWN, aligned_edge=LEFT, buff=0.18)
    height = max(1.4, content.get_height() + 0.45)

    rect = RoundedRectangle(
        width=width,
        height=height,
        corner_radius=0.16,
        fill_color=PANEL_DARK,
        fill_opacity=0.98,
        stroke_color=accent_color,
        stroke_width=2.2,
    )
    content.move_to(rect.get_center())
    content.align_to(rect, LEFT).shift(RIGHT * 0.25)
    return VGroup(rect, content)


def make_counter_row(
    label: str,
    value: str,
    accent_color: str,
    width: float = 3.8,
) -> VGroup:
    """Create a single metric counter row with label on the left and value on the right."""
    bg = RoundedRectangle(
        width=width,
        height=0.52,
        corner_radius=0.10,
        fill_color=PANEL_DARK,
        fill_opacity=0.95,
        stroke_color=BORDER_MUTED,
        stroke_width=1.5,
    )
    lbl = Text(label, font=FONT_MONO, font_size=16, color=TEXT_SECONDARY)
    val = Text(value, font=FONT_MONO, font_size=18, color=accent_color, weight="BOLD")
    lbl.move_to(bg.get_left() + RIGHT * (lbl.get_width() / 2 + 0.22))
    val.move_to(bg.get_right() + LEFT * (val.get_width() / 2 + 0.22))
    return VGroup(bg, lbl, val)


def make_boundary_line(
    y: float = 0.0,
    width: float = 12.6,
    label_text: Optional[str] = "USER SPACE  /  KERNEL SPACE BOUNDARY",
    gap_width: float = 4.8,
) -> VGroup:
    """Create a horizontal dashed boundary dividing User Space and Kernel Space."""
    if not label_text:
        if gap_width > 0:
            left_line = DashedLine(
                start=LEFT * (width / 2) + UP * y,
                end=LEFT * (gap_width / 2) + UP * y,
                stroke_color=COLOR_BRIDGE,
                stroke_width=2.5,
                dash_length=0.18,
            )
            right_line = DashedLine(
                start=RIGHT * (gap_width / 2) + UP * y,
                end=RIGHT * (width / 2) + UP * y,
                stroke_color=COLOR_BRIDGE,
                stroke_width=2.5,
                dash_length=0.18,
            )
            return VGroup(left_line, right_line)
        line = DashedLine(
            start=LEFT * (width / 2) + UP * y,
            end=RIGHT * (width / 2) + UP * y,
            stroke_color=COLOR_BRIDGE,
            stroke_width=2.5,
            dash_length=0.18,
        )
        return VGroup(line)

    badge_bg = RoundedRectangle(
        width=4.6,
        height=0.38,
        corner_radius=0.12,
        fill_color=BG_COLOR,
        fill_opacity=1.0,
        stroke_color=COLOR_BRIDGE,
        stroke_width=1.8,
    )
    badge_txt = Text(label_text, font=FONT_MONO, font_size=13, color=COLOR_BRIDGE, weight="BOLD")
    badge_txt.move_to(badge_bg.get_center())
    badge = VGroup(badge_bg, badge_txt).move_to(ORIGIN + UP * y)

    left_line = DashedLine(
        start=LEFT * (width / 2) + UP * y,
        end=LEFT * (badge_bg.get_width() / 2 + 0.14) + UP * y,
        stroke_color=COLOR_BRIDGE,
        stroke_width=2.5,
        dash_length=0.18,
    )
    right_line = DashedLine(
        start=RIGHT * (badge_bg.get_width() / 2 + 0.14) + UP * y,
        end=RIGHT * (width / 2) + UP * y,
        stroke_color=COLOR_BRIDGE,
        stroke_width=2.5,
        dash_length=0.18,
    )
    return VGroup(left_line, right_line, badge)

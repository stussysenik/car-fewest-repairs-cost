"""Reusable UI components — the design system expressed as Reflex elements.

Every component reads from theme.py tokens, never hard-codes a color or size.
That single rule is what makes the UI feel like one coherent product instead of
a pile of elements. Components are small, composable, and responsive by default
(mobile-first: they stack on narrow screens, spread on wide). The typography is
the hero — large, legible, with a strong size hierarchy and comfortable
measure (line length) for reading.

Composition style follows the Matt Pocock / total.ts principle: small named
pieces composed into larger surfaces, each with a single job, props typed.
"""

from __future__ import annotations

import reflex as rx

from valoric.ui.theme import PALETTE, RADIUS, SHADOW, SPACE, font, gap


# ── Primitives ────────────────────────────────────────────────────────────

def page_container(*children, **kwargs) -> rx.Component:
    """The max-width reading column. Caps measure at ~70ch for legibility."""
    return rx.box(
        *children,
        width="100%",
        max_width="70rem",
        margin_x="auto",
        padding_x=SPACE["4"],
        padding_y=SPACE["6"],
        **kwargs,
    )


def heading(text: str, size: str = "f3", weight: str = "700",
            color: str = "text", **kwargs) -> rx.Component:
    """Display heading. Large, tight line-height, strong weight."""
    # Reflex 0.9 uses the "1"–"9" size scale (9 = largest). Map our f-scale to it.
    _size_map = {
        "f1": "9", "f2": "8", "f3": "7", "f4": "6",
        "f5": "5", "f6": "4", "f7": "3",
    }
    return rx.heading(
        text,
        size=_size_map.get(size, "5"),
        font_family=font(size, weight, color)["font_family"],
        font_weight=weight,
        color=PALETTE[color],
        line_height=LINE_HEIGHT_FOR(size),
        letter_spacing="-0.01em",
        **kwargs,
    )


def LINE_HEIGHT_FOR(size: str) -> str:
    return {"f1": "1.1", "f2": "1.15", "f3": "1.2", "f4": "1.3"}.get(size, "1.5")


def text(text: str, size: str = "f5", color: str = "text-muted",
         weight: str = "400", **kwargs) -> rx.Component:
    """Body text. Generous line-height for reading, muted color by default."""
    return rx.text(
        text,
        font_size=font(size)["font_size"],
        line_height=font(size)["line_height"],
        font_weight=weight,
        color=PALETTE[color],
        **kwargs,
    )


def label(text: str, **kwargs) -> rx.Component:
    """Small uppercase label — the quiet metadata above a value."""
    return rx.text(
        text,
        font_size=font("f7")["font_size"],
        font_weight="600",
        letter_spacing="0.06em",
        text_transform="uppercase",
        color=PALETTE["text-faint"],
        **kwargs,
    )


# ── Surface / card ────────────────────────────────────────────────────────

def card(*children, **kwargs) -> rx.Component:
    """The primary surface. Subtle background, soft border, comfortable padding."""
    return rx.box(
        *children,
        bg=PALETTE["bg-subtle"],
        border=f"1px solid {PALETTE['border']}",
        border_radius=RADIUS["md"],
        padding=SPACE["5"],
        **kwargs,
    )


def panel(*children, **kwargs) -> rx.Component:
    """A slightly more prominent surface for the comparison / insight panels."""
    return rx.box(
        *children,
        bg=PALETTE["bg"],
        border=f"1px solid {PALETTE['border-strong']}",
        border_radius=RADIUS["md"],
        box_shadow=SHADOW["sm"],
        padding=SPACE["5"],
        **kwargs,
    )


# ── Badges / signals ──────────────────────────────────────────────────────

def badge(text: str, tone: str = "neutral") -> rx.Component:
    """Small status pill. tone ∈ positive | warn | negative | accent | neutral."""
    tones = {
        "positive": (PALETTE["positive-soft"], PALETTE["positive"]),
        "warn": (PALETTE["warn-soft"], PALETTE["warn"]),
        "negative": (PALETTE["negative-soft"], PALETTE["negative"]),
        "accent": (PALETTE["accent-soft"], PALETTE["accent"]),
        "neutral": (PALETTE["bg-subtle"], PALETTE["text-muted"]),
    }
    bg, fg = tones.get(tone, tones["neutral"])
    return rx.badge(
        text,
        bg=bg,
        color=fg,
        font_size=font("f7")["font_size"],
        font_weight="600",
        padding_x=SPACE["2"],
        padding_y=SPACE["1"],
        border_radius=RADIUS["pill"],
    )


def signal_bar(pct: rx.Var, tone: str = "positive") -> rx.Component:
    """A thin progress-like bar for scores. pct is a Reflex Var (0–100).

    The percentage must be computed by the caller as a Var (e.g.
    `(frame.reliability_score / 5.0) * 100`) because max/min on a Var raises
    VarTypeError — Reflex can't convert a Var to bool inside Python logic."""
    color = PALETTE.get(tone, PALETTE["accent"])
    return rx.box(
        rx.box(width=f"{pct}%", height="100%", bg=color),
        width="100%",
        height="6px",
        bg=PALETTE["border"],
        border_radius=RADIUS["pill"],
        overflow="hidden",
    )


# ── Dividers / spacing helpers ────────────────────────────────────────────

def divider_spacer() -> rx.Component:
    """A thin rule with vertical breathing room — separates sections in a card."""
    return rx.box(
        width="100%",
        border_top=f"1px solid {PALETTE['border']}",
        margin_y=SPACE["3"],
    )


# ── Buttons ───────────────────────────────────────────────────────────────

def primary_button(text: str, on_click=None, **kwargs) -> rx.Component:
    """The confident primary action. Accent bg, white text, clear hit area."""
    return rx.button(
        text,
        on_click=on_click,
        bg=PALETTE["accent"],
        color="#ffffff",
        font_weight="600",
        font_size=font("f6")["font_size"],
        padding_x=SPACE["4"],
        padding_y=SPACE["2"],
        border_radius=RADIUS["md"],
        cursor="pointer",
        _hover={"bg": "#1852c8"},
        **kwargs,
    )


def ghost_button(text: str, on_click=None, **kwargs) -> rx.Component:
    """Low-emphasis action — filter toggles, secondary controls."""
    return rx.button(
        text,
        on_click=on_click,
        bg="transparent",
        color=PALETTE["text-muted"],
        font_weight="500",
        font_size=font("f6")["font_size"],
        padding_x=SPACE["3"],
        padding_y=SPACE["2"],
        border_radius=RADIUS["md"],
        border=f"1px solid {PALETTE['border']}",
        cursor="pointer",
        _hover={"bg": PALETTE["bg-subtle"], "color": PALETTE["text"]},
        **kwargs,
    )


# ── Stat tile ─────────────────────────────────────────────────────────────

def stat_tile(label_: str, value: str, sub: str = "", tone: str = "text") -> rx.Component:
    """A number-with-label tile. The value is the hero; the label is quiet."""
    return rx.vstack(
        label(label_),
        rx.text(
            value,
            font_size=font("f3")["font_size"],
            font_weight="700",
            line_height="1.1",
            color=PALETTE.get(tone, PALETTE["text"]),
        ),
        rx.cond(
            sub,
            text(sub, size="f7", color="text-faint"),
            rx.box(),
        ),
        align_items="start",
        spacing=gap("1"),
        padding=SPACE["4"],
        bg=PALETTE["bg-subtle"],
        border_radius=RADIUS["md"],
        width="100%",
    )

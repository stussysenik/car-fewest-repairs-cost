"""Design system — a Tachyons-inspired token layer for the Reflex UI.

This is where the LVMH-level craft lives. The product is a reading-and-decision
tool, so the design system optimizes for one thing above all: legible,
confident typography with a strong hierarchy and generous whitespace. We port
the parts of Tachyons that matter for that — a disciplined type scale, a spacing
scale, a small neutral palette, and mobile-first responsive breakpoints — into
plain Python dicts that consume cleanly as Reflex `style={...}` props. No CSS
framework import, no build step: the tokens are the single source of truth and
every component reads from them.

Type scale (Tachyons f-scale, tuned for screen reading):
  f1 3.00rem  / f2 2.25rem / f3 1.50rem / f4 1.25rem / f5 1.00rem / f6 0.875rem / f7 0.75rem
Spacing scale (Tachyons): 0, .25rem(.1), .5(.2), 1(.3), 2(.4), 4(.5), 8(.6), 16(.7)
"""

from __future__ import annotations


# ── Color palette (neutral + one accent, light/dark aware) ────────────────
# Neutral greys chosen for long-form reading: warm enough to be friendly, cool
# enough to be serious. The accent is a single confident blue — used sparingly
# for the primary action and the "best" signal.

PALETTE = {
    "bg": "#ffffff",
    "bg-subtle": "#f7f7f5",       # panel / card surface
    "bg-inverted": "#1a1a1a",     # dark surfaces
    "border": "#e2e2dd",
    "border-strong": "#c8c8bf",
    "text": "#1a1a1a",            # primary text — near-black, not pure
    "text-muted": "#6b6b64",      # secondary text
    "text-faint": "#9a9a92",      # tertiary / labels
    "accent": "#1f5fdd",          # primary action, links
    "accent-soft": "#e8eefe",     # accent surface tint
    "positive": "#1a7a45",        # good / reliable / cheap
    "positive-soft": "#e6f4ec",
    "warn": "#b46200",            # caution / turbo risk
    "warn-soft": "#fdf3e4",
    "negative": "#c2362f",        # avoid / expensive
    "negative-soft": "#fbecea",
}

# Dark palette is swapped at runtime by the state (prefers-color-scheme).
PALETTE_DARK = {
    "bg": "#141414",
    "bg-subtle": "#1e1e1e",
    "bg-inverted": "#f2f2ed",
    "border": "#2e2e2c",
    "border-strong": "#444440",
    "text": "#f2f2ed",
    "text-muted": "#a8a89e",
    "text-faint": "#777770",
    "accent": "#5b8bff",
    "accent-soft": "#1b2436",
    "positive": "#4fba78",
    "positive-soft": "#16291f",
    "warn": "#e0a14a",
    "warn-soft": "#2e2414",
    "negative": "#e06a60",
    "negative-soft": "#2e1815",
}


# ── Type scale ────────────────────────────────────────────────────────────
TYPE = {
    "f1": "3.00rem",
    "f2": "2.25rem",
    "f3": "1.50rem",
    "f4": "1.25rem",
    "f5": "1.00rem",
    "f6": "0.875rem",
    "f7": "0.75rem",
}

# Line heights tuned per size: tighter for headings, generous for body.
LINE_HEIGHT = {
    "f1": "1.1",
    "f2": "1.15",
    "f3": "1.2",
    "f4": "1.3",
    "f5": "1.5",
    "f6": "1.5",
    "f7": "1.4",
}

# ── Spacing scale (rem) ──────────────────────────────────────────────────
SPACE = {
    "0": "0",
    "1": "0.25rem",
    "2": "0.5rem",
    "3": "0.75rem",
    "4": "1rem",
    "5": "1.5rem",
    "6": "2rem",
    "8": "3rem",
    "10": "4rem",
    "12": "6rem",
}

# ── Font stack ────────────────────────────────────────────────────────────
# System UI stack for body (fast, native-feeling, highly legible). A slightly
# heavier stack for display headings would go here if we added a web font.
FONTS = {
    "sans": (
        'ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, '
        'Helvetica, Arial, "Noto Sans", sans-serif'
    ),
    "mono": (
        'ui-monospace, "SF Mono", "JetBrains Mono", Menlo, Consolas, monospace'
    ),
}

# ── Reflex spacing scale (numeric "0"–"9") ───────────────────────────────
# Reflex 0.9 spacing/gap props accept the literal scale 0–9, not rem. Map our
# semantic names to that scale so components never pass raw rem into a spacing
# prop. Padding props accept any CSS string, so SPACE (rem) is still used there.
REFLEX_SPACE = {
    "0": "0", "1": "1", "2": "2", "3": "3", "4": "4",
    "5": "5", "6": "6", "8": "7", "10": "8", "12": "9",
}


def gap(size: str = "4") -> str:
    """A spacing/gap prop value on the Reflex numeric scale."""
    return REFLEX_SPACE.get(size, size)


# ── Radii / shadows (minimal) ─────────────────────────────────────────────
RADIUS = {"sm": "4px", "md": "8px", "lg": "12px", "pill": "9999px"}
SHADOW = {
    "sm": "0 1px 2px rgba(0,0,0,0.05)",
    "md": "0 2px 8px rgba(0,0,0,0.08)",
}


def font(size: str = "f5", weight: str = "400", color: str = "text") -> dict:
    """Build a typography style dict. The building block every text element uses."""
    return {
        "font_family": FONTS["sans"],
        "font_size": TYPE[size],
        "line_height": LINE_HEIGHT[size],
        "font_weight": weight,
        "color": PALETTE[color],
    }


def surface(variant: str = "plain") -> dict:
    """Surface backgrounds — plain (page), subtle (panel), inverted (dark)."""
    return {
        "plain": {"bg": PALETTE["bg"]},
        "subtle": {"bg": PALETTE["bg-subtle"]},
        "inverted": {"bg": PALETTE["bg-inverted"]},
    }[variant]

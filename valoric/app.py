"""The Valoric Car Intelligence app — the buying-concierge UI.

A data-first car search and comparison engine. The page is a reading-and-decision
surface: a quiet filter rail on the left, a ranked list of vehicle cards in the
middle, and a comparison + AI-insight panel that opens when you select cars.
Every interaction runs the same kernel predicates and scoring the MCP server
exposes, so the UI is the human front-end of the same intelligence other agents
query via tools. Built on Reflex (FRP), styled from a Tachyons-inspired design
system (theme.py), 100% responsive and mobile-first.
"""

from __future__ import annotations

import reflex as rx

from valoric.ai.insights import compare_vehicles
from valoric.ui import components as c
from valoric.ui.state import State
from valoric.ui.theme import PALETTE, RADIUS, SPACE, font


# ── Design tokens used directly in this file ──────────────────────────────
# (most styling lives in components.py; page-level layout lives here.)


# ── Header ────────────────────────────────────────────────────────────────

def header() -> rx.Component:
    """Brand + tagline. Quiet, confident, the first thing you read."""
    return rx.hstack(
        rx.heading("Valoric", size="xl", font_weight="800",
                    color=PALETTE["text"], letter_spacing="-0.02em"),
        rx.text("Car Intelligence", font_size=font("f4")["font_size"],
                 color=PALETTE["text-muted"], font_weight="500"),
        rx.spacer(),
        rx.text("data-first buying concierge", font_size=font("f7")["font_size"],
                 color=PALETTE["text-faint"], font_weight="500",
                 display=["none", "none", "block"]),
        width="100%",
        padding_y=SPACE["4"],
        border_bottom=f"1px solid {PALETTE['border']}",
        align_items="baseline",
        spacing=SPACE["3"],
    )


# ── Filter rail ───────────────────────────────────────────────────────────

def filter_rail() -> rx.Component:
    """The buyer-intent controls. Every control maps to a kernel predicate."""
    return rx.vstack(
        c.label("Search"),
        rx.input(
            placeholder="Make, model, engine code…",
            value=State.query,
            on_change=State.set_query,
            width="100%",
            bg=PALETTE["bg"],
            border_color=PALETTE["border-strong"],
            border_radius=RADIUS["md"],
        ),
        rx.cond(
            State.query,
            rx.text(f"{State.result_count} match{'es' if State.result_count != 1 else ''}",
                    font_size=font("f7")["font_size"], color=PALETTE["text-faint"]),
            rx.box(),
        ),
        c.divider_spacer(),
        c.label("Aspiration"),
        rx.hstack(
            *[_filter_chip(label, val, State.aspiration_filter, State.set_aspiration_filter)
              for label, val in [("All", "all"), ("Naturally aspirated", "natural"), ("Turbo / forced", "forced")]],
            wrap="wrap", spacing=SPACE["2"],
        ),
        c.label("Drivetrain"),
        rx.hstack(
            *[_filter_chip(label, val, State.drivetrain_filter, State.set_drivetrain_filter)
              for label, val in [("All", "all"), ("FWD", "fwd"), ("AWD / 4WD", "awd")]],
            wrap="wrap", spacing=SPACE["2"],
        ),
        c.label(f"Budget max ${State.max_budget:,}"),
        rx.slider(
            min=5000, max=40000, step=1000,
            value=State.max_budget, on_change=State.set_max_budget,
            width="100%", color_scheme="blue",
        ),
        c.label(f"Min reliability {State.min_reliability}"),
        rx.slider(
            min=0.0, max=5.0, step=0.5,
            value=State.min_reliability, on_change=State.set_min_reliability,
            width="100%", color_scheme="blue",
        ),
        rx.checkbox("Clears 200,000 km", checked=State.only_200k,
                     on_change=State.set_only_200k),
        c.divider_spacer(),
        c.label("Sort by"),
        rx.select(
            ["tco", "reliability", "repair_cost", "price"],
            value=State.sort_by, on_change=State.set_sort,
            width="100%",
        ),
        align_items="start",
        spacing=SPACE["3"],
        padding=SPACE["5"],
        bg=PALETTE["bg-subtle"],
        border_radius=RADIUS["md"],
        width="100%",
    )


def _filter_chip(label: str, value: str, current: rx.Var, setter) -> rx.Component:
    """A toggle chip. Active = accent tint; idle = ghost."""
    return rx.cond(
        current == value,
        rx.button(label, on_click=lambda: setter(value),
                    bg=PALETTE["accent-soft"], color=PALETTE["accent"],
                    font_weight="600", border_radius=RADIUS["pill"],
                    padding_x=SPACE["3"], padding_y=SPACE["1"],
                    font_size=font("f6")["font_size"]),
        rx.button(label, on_click=lambda: setter(value),
                    bg="transparent", color=PALETTE["text-muted"],
                    border=f"1px solid {PALETTE['border']}",
                    border_radius=RADIUS["pill"],
                    padding_x=SPACE["3"], padding_y=SPACE["1"],
                    font_size=font("f6")["font_size"]),
    )


# ── Vehicle card ──────────────────────────────────────────────────────────

def vehicle_card(frame: VehicleFrame) -> rx.Component:
    """One result. The TCO is the hero number; reliability and NA status are the
    key signals; a select control feeds the comparison panel."""
    is_selected = State.selected_ids.contains(frame.vehicle_id)
    tone = "positive" if frame.is_naturally_aspirated else "warn"
    return rx.vstack(
        rx.hstack(
            rx.vstack(
                c.heading(frame.name, size="f4", weight="700"),
                rx.text(f"{frame.engine_code} {frame.displacement_l}L {frame.engine_type} · "
                        f"{frame.drivetrain} · {frame.horsepower}hp",
                        font_size=font("f6")["font_size"], color=PALETTE["text-muted"]),
                align_items="start", spacing="0",
            ),
            rx.spacer(),
            c.badge("selected" if is_selected else "select",
                    tone="accent" if is_selected else "neutral"),
            width="100%", align_items="start",
        ),
        # hero stat: total cost of ownership
        rx.hstack(
            rx.vstack(
                c.label("Total cost / 150,000 km"),
                rx.text(f"${frame.total_cost_150k:,}",
                        font_size=font("f2")["font_size"], font_weight="800",
                        line_height="1.05", color=PALETTE["text"]),
                rx.text(f"${frame.typical_used_price:,} buy + ${frame.repair_cost_per_150k:,} repairs",
                        font_size=font("f7")["font_size"], color=PALETTE["text-faint"]),
                align_items="start", spacing="0",
            ),
            rx.spacer(),
            rx.vstack(
                c.badge("naturally aspirated" if frame.is_naturally_aspirated else "turbo / forced",
                        tone=tone),
                rx.cond(
                    frame.rated_to_200k,
                    c.badge("200k+ km", tone="positive"),
                    rx.box(),
                ),
                align_items="end", spacing=SPACE["2"],
            ),
            width="100%", padding_y=SPACE["3"],
        ),
        # reliability bar
        rx.vstack(
            c.label(f"Reliability {frame.reliability_score} / 5"),
            c.signal_bar(frame.reliability_score, 5.0,
                         tone="positive" if frame.reliability_score >= 4 else "warn"),
            align_items="start", spacing="0", width="100%",
        ),
        c.divider_spacer(),
        # failure intelligence (the one-step-ahead differentiator)
        rx.cond(
            frame.common_failure_points,
            rx.vstack(
                c.label("One step ahead — typical failures"),
                rx.text(
                    frame.common_failure_points.to_string()
                    if hasattr(frame.common_failure_points, "to_string")
                    else ", ".join(frame.common_failure_points),
                    font_size=font("f6")["font_size"], color=PALETTE["text-muted"],
                ),
                rx.text(f"usually around {frame.failure_mileage_typical:,} km",
                        font_size=font("f7")["font_size"], color=PALETTE["text-faint"]),
                align_items="start", spacing=SPACE["1"],
            ),
            rx.vstack(
                c.label("One step ahead"),
                rx.text("No widely reported failures — boring is beautiful.",
                        font_size=font("f6")["font_size"], color=PALETTE["positive"]),
                align_items="start", spacing=SPACE["1"],
            ),
        ),
        align_items="start",
        spacing=SPACE["2"],
        padding=SPACE["5"],
        bg=PALETTE["bg"],
        border=f"1px solid {PALETTE['border-strong']}",
        border_radius=RADIUS["md"],
        # flat by default; shadow on hover signals the card is selectable
        _hover={"box_shadow": "0 2px 8px rgba(0,0,0,0.08)"},
        width="100%",
        on_click=lambda: State.toggle_select(frame.vehicle_id),
        cursor="pointer",
    )


# ── Comparison + AI panel ─────────────────────────────────────────────────

def comparison_panel() -> rx.Component:
    """Slide-in panel: head-to-head table + generative AI insight on selection."""
    return rx.cond(
        State.selected_ids.length() > 0,
        c.panel(
            rx.vstack(
                rx.hstack(
                    c.heading("Compare & decide", size="f4"),
                    rx.spacer(),
                    rx.cond(
                        State.selected_ids.length() > 1,
                        c.ghost_button("AI insight", on_click=run_ai_insight),
                        rx.box(),
                    ),
                    c.ghost_button("Clear", on_click=State.clear_selection),
                    width="100%", align_items="center",
                ),
                # head-to-head table
                _comparison_table(),
                # AI insight
                rx.cond(
                    State.insight != "",
                    rx.vstack(
                        c.label("Generative insight"),
                        rx.text(State.insight, font_size=font("f6")["font_size"],
                                 color=PALETTE["text-muted"], white_space="pre-wrap"),
                        align_items="start", spacing=SPACE["2"], width="100%",
                        padding_top=SPACE["4"],
                    ),
                    rx.box(),
                ),
                align_items="start", spacing=SPACE["4"], width="100%",
            ),
        ),
        rx.box(),
    )


def _comparison_table() -> rx.Component:
    """Compact head-to-head of the selected vehicles across the key numbers."""
    return rx.table(
        rx.thead(
            rx.tr(
                rx.th(""),
                rx.foreach(State.selected_frames, lambda f: rx.th(
                    f.name, font_size=font("f6")["font_size"],
                    color=PALETTE["text"], font_weight="600",
                )),
            )
        ),
        rx.tbody(
            _table_row("Price", lambda f: f"${f.typical_used_price:,}"),
            _table_row("Engine", lambda f: f"{f.engine_code} {f.engine_type}"),
            _table_row("Aspiration", lambda f: f.aspiration),
            _table_row("Repair / 150k", lambda f: f"${f.repair_cost_per_150k:,}"),
            _table_row("Total / 150k", lambda f: f"${f.total_cost_150k:,}", emphasize=True),
            _table_row("Reliability", lambda f: f"{f.reliability_score}/5"),
            _table_row("Life expectancy", lambda f: f"{f.life_expectancy_km:,}km"),
        ),
        width="100%",
        font_size=font("f6")["font_size"],
    )


def _table_row(label: str, fn, emphasize: bool = False) -> rx.Component:
    return rx.tr(
        rx.td(label, font_weight="600", color=PALETTE["text-muted"]),
        rx.foreach(State.selected_frames, lambda f: rx.td(
            fn(f),
            font_weight="700" if emphasize else "400",
            color=PALETTE["text"] if emphasize else PALETTE["text-muted"],
        )),
    )


def run_ai_insight() -> None:
    """Trigger the generative comparison for the selected set."""
    frames = State.selected_frames
    if len(frames) >= 2:
        State.insight = compare_vehicles(frames)


# ── Page assembly ─────────────────────────────────────────────────────────

def index() -> rx.Component:
    """The buying-concierge page. Filter rail + ranked cards + compare panel."""
    return c.page_container(
        header(),
        rx.vstack(
            c.heading("Find the cheapest car to own for 150,000 km", size="f2"),
            c.text("Simple engineering, proven reliability, the all-in cost — "
                   "and the failures that catch buyers off guard.",
                   size="f5"),
            spacing=SPACE["2"], padding_y=SPACE["6"],
        ),
        # responsive grid: rail on top for mobile, side for desktop
        rx.flex(
            # filter rail — full width on mobile, fixed column on desktop
            rx.box(filter_rail(), width="100%", flex_basis=["100%", "100%", "30%"],
                   min_width=["100%", "100%", "16rem"]),
            # main column: cards + compare panel
            rx.vstack(
                rx.foreach(State.sorted_frames, vehicle_card),
                rx.cond(
                    State.sorted_frames.length() == 0,
                    c.card(c.text("No vehicles match yet — widen the filters.",
                                  color=PALETTE["text-muted"])),
                    rx.box(),
                ),
                comparison_panel(),
                align_items="start", spacing=SPACE["4"], width="100%",
            ),
            direction=["column", "column", "row"],
            align_items="start",
            gap=SPACE["5"],
            width="100%",
        ),
        # footer
        rx.hstack(
            c.text("Valoric Car Intelligence · data-first buying concierge",
                   size="f7"),
            width="100%", padding_y=SPACE["8"],
            border_top=f"1px solid {PALETTE['border']}",
            margin_top=SPACE["8"],
        ),
    )


# ── App + theme ───────────────────────────────────────────────────────────

style = {
    "font_family": font("f5")["font_family"],
    "background_color": PALETTE["bg"],
}

app = rx.App(
    style=style,
    theme=rx.theme(appearance="light", accent_color="blue", radius="medium"),
)
app.add_page(index, route="/", title="Valoric Car Intelligence")

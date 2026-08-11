"""The Reflex State — the FRP store that makes the kernel interactive.

This is the 'sense' half of the Valoric loop. The State holds the buyer's search
and filter intent (the sense), runs the kernel's predicates against the dataset
(match), and the components render the ranked results (act). Every filter is a
composable predicate from kernel/predicates.py, so the UI is just a friendly
front-end over the same pure logic the MCP server and AI layer use. Selecting
cars for comparison feeds the AI insights panel.

Reactive vars are plain state; computed vars (filtered/sorted/scored) derive
from them — immutable-in-spirit: we never mutate the dataset, only derive views.
"""

from __future__ import annotations

import reflex as rx

from valoric.data.loader import load_all
from valoric.kernel import predicates as P
from valoric.kernel.engine import default_engine
from valoric.kernel.frame import VehicleFrame


class State(rx.State):
    """The single source of UI truth. Dataset loads once; everything else derives."""

    # ── Dataset (loaded once on mount) ─────────────────────────────────────
    frames: list[VehicleFrame] = load_all()

    # ── Sense: the buyer's intent ─────────────────────────────────────────
    query: str = ""                       # free-text search over name/engine
    aspiration_filter: str = "all"        # all | natural | forced (turbo+)
    drivetrain_filter: str = "all"        # all | fwd | rwd | awd
    max_budget: int = 30000
    min_reliability: float = 0.0
    only_200k: bool = False               # lasts_200k_p
    sort_by: str = "tco"                  # tco | reliability | repair_cost | price

    # ── Selection (feeds the comparison + AI panel) ────────────────────────
    selected_ids: list[str] = []

    # ── AI insight ─────────────────────────────────────────────────────────
    insight: str = ""
    insight_loading: bool = False

    # ── Derived: filtered + sorted view ────────────────────────────────────

    @rx.var
    def filtered_frames(self) -> list[VehicleFrame]:
        """Apply every active filter as a predicate composition. The core loop."""
        q = self.query.strip().lower()
        frames = self.frames

        # text search (name or engine code)
        if q:
            frames = [
                f for f in frames
                if q in f.name.lower() or q in f.engine_code.lower()
            ]

        # aspiration
        if self.aspiration_filter == "natural":
            frames = [f for f in frames if P.naturally_aspirated_p(f)]
        elif self.aspiration_filter == "forced":
            frames = [f for f in frames if not P.naturally_aspirated_p(f)]

        # drivetrain
        if self.drivetrain_filter == "fwd":
            frames = [f for f in frames if f.drivetrain == "FWD"]
        elif self.aspiration_filter == "rwd":
            frames = [f for f in frames if f.drivetrain == "RWD"]
        elif self.drivetrain_filter == "awd":
            frames = [f for f in frames if f.drivetrain in ("AWD", "4WD")]

        # budget + reliability + longevity gates
        frames = [f for f in frames if f.typical_used_price <= self.max_budget]
        frames = [f for f in frames if f.reliability_score >= self.min_reliability]
        if self.only_200k:
            frames = [f for f in frames if P.lasts_200k_p(f)]

        return frames

    @rx.var
    def sorted_frames(self) -> list[VehicleFrame]:
        """Sort the filtered view. The headline sort is total cost of ownership."""
        frames = list(self.filtered_frames)
        if self.sort_by == "tco":
            frames.sort(key=lambda f: f.total_cost_150k)
        elif self.sort_by == "reliability":
            frames.sort(key=lambda f: f.reliability_score, reverse=True)
        elif self.sort_by == "repair_cost":
            frames.sort(key=lambda f: f.repair_cost_per_150k)
        elif self.sort_by == "price":
            frames.sort(key=lambda f: f.typical_used_price)
        return frames

    @rx.var
    def result_count(self) -> int:
        return len(self.sorted_frames)

    @rx.var
    def selected_frames(self) -> list[VehicleFrame]:
        by_id = {f.vehicle_id: f for f in self.frames}
        return [by_id[vid] for vid in self.selected_ids if vid in by_id]

    # ── Actions ────────────────────────────────────────────────────────────

    def toggle_select(self, vehicle_id: str) -> None:
        """Add/remove a vehicle from the comparison set (max 4)."""
        if vehicle_id in self.selected_ids:
            self.selected_ids = [v for v in self.selected_ids if v != vehicle_id]
        elif len(self.selected_ids) < 4:
            self.selected_ids = [*self.selected_ids, vehicle_id]

    def clear_selection(self) -> None:
        self.selected_ids = []

    def set_sort(self, sort: str) -> None:
        self.sort_by = sort

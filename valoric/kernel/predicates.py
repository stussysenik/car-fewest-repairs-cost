"""Composable predicates — the pure boolean vocabulary of the kernel.

Every predicate is a pure function (frame) -> bool. They encode the conditions
a buyer cares about: no turbos, cheap to repair, reliable past 200k km. They are
the vocabulary; the match engine (engine.py) composes them with AND/OR/NOT into
buyer-profile scenes. This mirrors the Valoric creative-OS predicate catalog
(`urban-p`, `speeding-p`, ...) and the Lean4 discipline: total, side-effect-free,
exhaustively testable.

Contract (enforced by convention, like the original kernel):
  1. accept exactly one VehicleFrame
  2. return bool (never raise, never return other values)
  3. be side-effect free
  4. declare its meaning in the docstring
"""

from __future__ import annotations

from valoric.kernel.frame import VehicleFrame


# --- Aspiration / engineering-simplicity predicates ---

def naturally_aspirated_p(frame: VehicleFrame) -> bool:
    """Is the engine naturally aspirated (no turbo, no supercharger)?

    Buyers who prioritize simple, cheap-to-repair engineering filter on this —
    turbos and superchargers add heat, complexity, and failure points."""
    return frame.is_naturally_aspirated


def no_turbo_p(frame: VehicleFrame) -> bool:
    """Alias kept for readable scene definitions: 'no-turbo-p' reads better than
    'naturally-aspirated-p' in some buyer profiles. Same condition."""
    return frame.aspiration in ("natural",)


def simple_engine_p(frame: VehicleFrame) -> bool:
    """Simple, proven powertrain: naturally aspirated AND a classic layout
    (V6 or I4). Excludes exotic layouts that complicate DIY repair."""
    return frame.is_naturally_aspirated and frame.engine_type in ("V6", "I4", "I6")


# --- Reliability / longevity predicates ---

def reliable_p(frame: VehicleFrame, threshold: float = 4.0) -> bool:
    """Does the vehicle meet a reliability threshold on the 0-5 scale?

    threshold (float, default 4.0): minimum reliability_score to pass."""
    return frame.reliability_score >= threshold


def lasts_200k_p(frame: VehicleFrame) -> bool:
    """Is the powertrain commonly rated to exceed 200,000 km?

    This is the 'buy it and drive it forever' filter — the single strongest
    signal for total-cost-of-ownership buyers."""
    return frame.rated_to_200k


def low_failure_risk_p(frame: VehicleFrame) -> bool:
    """Few or no known common failure points — the 'boring is beautiful' filter."""
    return len(frame.common_failure_points) <= 1


# --- Repair-cost predicates (the core differentiator) ---

def cheap_repair_p(frame: VehicleFrame, max_per_150k: int = 4000) -> bool:
    """Is estimated repair cost over 150,000 km below the threshold?

    max_per_150k (int, default $4000): maximum acceptable repair spend over
    150,000 km. This is the headline filter the product is built around."""
    return frame.repair_cost_per_150k <= max_per_150k


def cheap_annual_p(frame: VehicleFrame, max_annual: int = 600) -> bool:
    """Is the average annual repair cost below threshold?"""
    return frame.annual_repair_cost <= max_annual


def low_tco_p(frame: VehicleFrame, max_total: int = 25000) -> bool:
    """Is total cost of ownership (purchase + 150k repair) below threshold?"""
    return frame.total_cost_150k <= max_total


# --- Economics / value predicates ---

def under_budget_p(frame: VehicleFrame, budget: int = 18000) -> bool:
    """Is the typical used price at or under the buyer's budget?"""
    return frame.typical_used_price <= budget


def good_value_p(frame: VehicleFrame) -> bool:
    """Cheap to buy AND cheap to fix — the value sweet spot."""
    return frame.typical_used_price <= 15000 and frame.repair_cost_per_150k <= 3500


# --- Usability predicates ---

def fuel_efficient_p(frame: VehicleFrame, min_mpg: float = 22.0) -> bool:
    """Combined MPG at/above threshold — long-term fuel savings."""
    return frame.mpg_combined >= min_mpg


def family_size_p(frame: VehicleFrame, min_seats: int = 5) -> bool:
    """Enough seating for a family."""
    return frame.seating >= min_seats


def awd_p(frame: VehicleFrame) -> bool:
    """All-wheel or four-wheel drive — for weather/terrain buyers."""
    return frame.drivetrain in ("AWD", "4WD")


# --- Composition helper ---

def all_predicates(*predicates) -> callable:
    """Return a new predicate that is the AND of all inputs.

    Usage: strict = all_predicates(naturally_aspirated_p, lasts_200k_p, cheap_repair_p)
    Keeps scene definitions declarative, matching the original kernel's
    `(and (urban-p frame) (calm-p frame))` composition style."""
    def composed(frame: VehicleFrame) -> bool:
        return all(p(frame) for p in predicates)
    composed.__name__ = "and_" + "_".join(p.__name__ for p in predicates)
    return composed

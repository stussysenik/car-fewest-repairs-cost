"""VehicleFrame — the immutable single source of truth for one vehicle.

Mirrors the Valoric creative-OS `car-frame` (see the stussy kernel): one frozen
snapshot per vehicle, computed once from raw data, read everywhere downstream.
Every predicate, score, and insight reads from this struct — never from raw
fields directly. This is the Lean4-flavored contract: immutable data in, pure
functions out, no hidden state.

Field dictionary follows the car-frame datasheet convention: every slot has a
documented unit, range, and the consumers that read it.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import FrozenSet


@dataclass(frozen=True, slots=True)
class VehicleFrame:
    """One frozen snapshot of a vehicle's buying-relevant state.

    Immutability is the contract: once constructed, a frame never changes. To
    represent a new state, build a new frame. All slots are typed for
    documentation and a future typed-migration (the Coalton path in the
    original kernel).
    """

    # --- Identity ---
    vehicle_id: str
    make: str
    model: str
    trim: str
    year: int

    # --- Engine / powertrain (the "no turbos, simple engineering" axis) ---
    engine_code: str            # e.g. "2GR-FSE", "J35Z6"
    engine_type: str            # "V6" | "I4" | "V8" | "I6" | "V10" | "V12"
    displacement_l: float       # liters
    aspiration: str             # "natural" | "turbo" | "supercharged" | "twin-turbo"
    fuel: str                   # "gasoline" | "diesel" | "hybrid" | "phev"
    horsepower: int
    torque_lbft: int
    transmission: str           # "6AT" | "8AT" | "CVT" | "DCT" | "5MT" ...
    drivetrain: str             # "FWD" | "RWD" | "AWD" | "4WD"

    # --- Efficiency / usability ---
    mpg_city: float
    mpg_highway: float
    weight_kg: float
    seating: int

    # --- Economics (the "close the deal" axis) ---
    msrp_new: int               # USD, when new
    typical_used_price: int     # USD, current market
    price_range_low: int
    price_range_high: int

    # --- Reliability / longevity (the "one step ahead" axis) ---
    reliability_score: float    # 0.0 (avoid) → 5.0 (bulletproof)
    life_expectancy_km: int     # typical engine/transmission life
    rated_to_200k: bool         # does the powertrain commonly exceed 200,000 km

    # --- Repair cost (the core filter: cheapest repair per 150k km) ---
    annual_repair_cost: int     # USD per year, average
    repair_cost_per_150k: int   # USD estimated total repair over 150,000 km
    major_service_cost: int     # USD, the big timed service (timing, etc.)

    # --- Failure intelligence (what the AI layer expands) ---
    common_failure_points: tuple[str, ...]   # immutable tuple, not list
    failure_mileage_typical: int             # km at which failures cluster

    # --- Deal-closing features ---
    standout_features: tuple[str, ...]

    # --- Provenance ---
    sources: tuple[str, ...]   # marketplaces / datasets this record merges

    tags: FrozenSet[str] = field(default_factory=frozenset)

    # --- Derived accessors (computed in post_init, no mutation) ---
    name: str = field(init=False)
    full_name: str = field(init=False)
    is_naturally_aspirated: bool = field(init=False)
    total_cost_150k: int = field(init=False)
    mpg_combined: float = field(init=False)

    def __post_init__(self):
        object.__setattr__(self, 'name', f"{self.year} {self.make} {self.model} {self.trim}")
        object.__setattr__(self, 'full_name', f"{self.year} {self.make} {self.model} {self.trim} ({self.engine_code})")
        object.__setattr__(self, 'is_naturally_aspirated', self.aspiration == "natural")
        object.__setattr__(self, 'total_cost_150k', self.typical_used_price + self.repair_cost_per_150k)
        object.__setattr__(self, 'mpg_combined', round((self.mpg_city + self.mpg_highway) / 2.0, 1))


def make_vehicle_id(make: str, model: str, trim: str, year: int) -> str:
    """Canonical id helper — keeps ids consistent across the data layer."""
    slug = lambda s: s.lower().replace(" ", "-").replace("/", "-")
    return f"{slug(make)}-{slug(model)}-{slug(trim)}-{year}"

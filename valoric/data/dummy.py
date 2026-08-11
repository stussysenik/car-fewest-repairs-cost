"""Lorem-ipsum dummy layer for UI scaffolding and offline development.

When there's no API key, no network, or the UI is being built before the real
dataset is wired, this module generates plausible placeholder frames. They are
clearly marked (vehicle_id prefix `dummy-`, reliability_score 0.0) so they can
never be mistaken for real data. The shape is identical to seed frames — the
UI, kernel, and AI layers consume them interchangeably.
"""

from __future__ import annotations

from valoric.kernel.frame import VehicleFrame

# A small, obviously-fake catalog. Names are deliberately generic.
_DUMMY_RAW: list[dict] = [
    {
        "vehicle_id": f"dummy-sedan-{i}",
        "make": "Acme", "model": f"Model-{chr(65 + i)}", "trim": "Base",
        "year": 2014 + i,
        "engine_code": "DUMMY", "engine_type": "I4", "displacement_l": 2.0,
        "aspiration": "natural", "fuel": "gasoline",
        "horsepower": 160, "torque_lbft": 155,
        "transmission": "6AT", "drivetrain": "FWD",
        "mpg_city": 24.0, "mpg_highway": 32.0, "weight_kg": 1450, "seating": 5,
        "msrp_new": 22000, "typical_used_price": 9000 + i * 500,
        "price_range_low": 7000, "price_range_high": 12000,
        "reliability_score": 0.0, "life_expectancy_km": 200000,
        "rated_to_200k": True,
        "annual_repair_cost": 500, "repair_cost_per_150k": 4000,
        "major_service_cost": 700,
        "common_failure_points": ("lorem-placeholder",),
        "failure_mileage_typical": 130000,
        "standout_features": ("lorem ipsum dolor sit amet",),
        "sources": ("dummy",),
        "tags": {"dummy"},
    }
    for i in range(6)
]


def load_dummy() -> list[VehicleFrame]:
    """Materialize the dummy catalog as frozen frames. Clearly marked as fake."""
    frames: list[VehicleFrame] = []
    for row in _DUMMY_RAW:
        data = {k: (frozenset(v) if k == "tags" else v) for k, v in row.items()}
        frames.append(VehicleFrame(**data))
    return frames

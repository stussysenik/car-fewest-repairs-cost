"""Tests for the composable predicates — the kernel's boolean vocabulary.

The original Valoric kernel flagged 'no tests' as a critical gap; this closes it
for the buying-domain port. Each predicate gets the three-case strategy from the
predicate-catalog spec: positive, negative, edge. Run with `pytest` or `python -m
pytest`. Frames are frozen dataclasses, so constructing test fixtures is trivial
and the tests are fully deterministic (Lean4-flavored: same input, same output).
"""

from __future__ import annotations

from valoric.kernel.frame import VehicleFrame
from valoric.kernel import predicates as P


def _frame(**overrides) -> VehicleFrame:
    """Build a frame with sensible defaults, overriding only what the test needs."""
    base = dict(
        vehicle_id="test", make="Test", model="T", trim="Base", year=2016,
        engine_code="TEST", engine_type="V6", displacement_l=3.5,
        aspiration="natural", fuel="gasoline",
        horsepower=250, torque_lbft=240,
        transmission="6AT", drivetrain="AWD",
        mpg_city=20.0, mpg_highway=28.0, weight_kg=1700, seating=5,
        msrp_new=35000, typical_used_price=15000,
        price_range_low=12000, price_range_high=19000,
        reliability_score=4.5, life_expectancy_km=280000, rated_to_200k=True,
        annual_repair_cost=500, repair_cost_per_150k=3000, major_service_cost=800,
        common_failure_points=("water-pump",), failure_mileage_typical=150000,
        standout_features=("reliable",), sources=("test",), tags=frozenset(),
    )
    base.update(overrides)
    return VehicleFrame(**base)


# --- Aspiration predicates ---

def test_naturally_aspirated_positive():
    assert P.naturally_aspirated_p(_frame(aspiration="natural")) is True

def test_naturally_aspirated_negative():
    assert P.naturally_aspirated_p(_frame(aspiration="turbo")) is False

def test_naturally_aspirated_edge_supercharged():
    assert P.naturally_aspirated_p(_frame(aspiration="supercharged")) is False

def test_simple_engine():
    assert P.simple_engine_p(_frame(aspiration="natural", engine_type="V6")) is True
    assert P.simple_engine_p(_frame(aspiration="turbo", engine_type="V6")) is False
    assert P.simple_engine_p(_frame(aspiration="natural", engine_type="V8")) is False


# --- Reliability predicates ---

def test_reliable_threshold():
    assert P.reliable_p(_frame(reliability_score=4.5), threshold=4.0) is True
    assert P.reliable_p(_frame(reliability_score=3.5), threshold=4.0) is False
    assert P.reliable_p(_frame(reliability_score=4.0), threshold=4.0) is True  # boundary

def test_lasts_200k():
    assert P.lasts_200k_p(_frame(rated_to_200k=True)) is True
    assert P.lasts_200k_p(_frame(rated_to_200k=False)) is False

def test_low_failure_risk():
    assert P.low_failure_risk_p(_frame(common_failure_points=())) is True
    assert P.low_failure_risk_p(_frame(common_failure_points=("a",))) is True
    assert P.low_failure_risk_p(_frame(common_failure_points=("a", "b"))) is False


# --- Repair-cost predicates ---

def test_cheap_repair():
    assert P.cheap_repair_p(_frame(repair_cost_per_150k=3000), max_per_150k=4000) is True
    assert P.cheap_repair_p(_frame(repair_cost_per_150k=5000), max_per_150k=4000) is False
    assert P.cheap_repair_p(_frame(repair_cost_per_150k=4000), max_per_150k=4000) is True  # boundary

def test_low_tco():
    # total_cost_150k = price + repair
    assert P.low_tco_p(_frame(typical_used_price=15000, repair_cost_per_150k=3000), max_total=25000) is True
    assert P.low_tco_p(_frame(typical_used_price=25000, repair_cost_per_150k=5000), max_total=25000) is False


# --- Composition ---

def test_all_predicates_composition():
    composed = P.all_predicates(P.naturally_aspirated_p, P.lasts_200k_p)
    assert composed(_frame(aspiration="natural", rated_to_200k=True)) is True
    assert composed(_frame(aspiration="turbo", rated_to_200k=True)) is False


# --- Frame invariants ---

def test_frame_immutability():
    f = _frame()
    try:
        f.reliability_score = 1.0
        raised = False
    except AttributeError:
        raised = True
    assert raised, "frozen dataclass should reject mutation"

def test_total_cost_derived():
    f = _frame(typical_used_price=15000, repair_cost_per_150k=3000)
    assert f.total_cost_150k == 18000

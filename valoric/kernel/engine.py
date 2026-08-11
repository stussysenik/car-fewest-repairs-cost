"""Match/score engine + buyer-profile scene registry.

This is the `match-scene` of the Valoric kernel, translated to the buying domain.
Each 'scene' is a buyer profile (e.g. 'budget-reliable', 'no-turbo-longevity') —
a named bundle of predicates. The engine scores every VehicleFrame against every
scene and returns the best matches, ranked. Scoring is a pure function: the same
frame + registry always yields the same ranking (Lean4-flavored determinism).

Architecture (mirrors the original kernel):
    frames → engine.score_all(frames) → list[(frame, scene, score)] sorted desc
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from valoric.kernel.frame import VehicleFrame

# A predicate is any callable (frame) -> bool. Kept loose so lambdas and the
# all_predicates() composer both work.
Predicate = Callable[[VehicleFrame], bool]


@dataclass(frozen=True)
class BuyerProfile:
    """A buyer profile 'scene' — a named, documented bundle of predicates.

    Mirrors the Valoric `scene` struct (name, description, conditions, action).
    `conditions` is the AND-ed predicate list; `boost` is an optional scoring
    weight so the UI can surface the most relevant profiles first."""
    name: str
    description: str
    conditions: tuple[Predicate, ...]
    boost: float = 1.0


@dataclass(frozen=True)
class MatchResult:
    """One scored match between a frame and a buyer profile.

    `score` is 0.0–1.0 (fraction of conditions met); `passed` / `failed` name
    the predicates, so the UI can explain *why* a car did or didn't fit."""
    frame: VehicleFrame
    profile: BuyerProfile
    score: float
    passed: tuple[str, ...]
    failed: tuple[str, ...]

    @property
    def is_full_match(self) -> bool:
        return self.score >= 1.0


class ScoringEngine:
    """Scores frames against a registry of buyer-profile scenes.

    The registry is a plain dict (the Valoric `*scene-registry*` hash-table),
    extensible at runtime without restart — new profiles can be added live."""

    def __init__(self) -> None:
        self._registry: dict[str, BuyerProfile] = {}

    def register(self, profile: BuyerProfile) -> None:
        """Add a buyer-profile scene to the registry. Idempotent by name."""
        self._registry[profile.name] = profile

    def profiles(self) -> list[BuyerProfile]:
        return list(self._registry.values())

    def score(self, frame: VehicleFrame, profile: BuyerProfile) -> MatchResult:
        """Score one frame against one profile. Pure function."""
        passed, failed = [], []
        for pred in profile.conditions:
            name = getattr(pred, "__name__", str(pred))
            if pred(frame):
                passed.append(name)
            else:
                failed.append(name)
        total = len(profile.conditions) or 1
        score = (len(passed) / total) * profile.boost
        return MatchResult(
            frame=frame,
            profile=profile,
            score=min(score, 1.0),
            passed=tuple(passed),
            failed=tuple(failed),
        )

    def score_all(
        self, frames: list[VehicleFrame]
    ) -> dict[str, list[MatchResult]]:
        """Score every frame against every profile, each list ranked by score.

        Returns {profile_name: [MatchResult] descending by score}. The UI and
        the MCP server both consume this shape."""
        results: dict[str, list[MatchResult]] = {}
        for profile in self._registry.values():
            ranked = sorted(
                (self.score(f, profile) for f in frames),
                key=lambda r: r.score,
                reverse=True,
            )
            results[profile.name] = ranked
        return results

    def best_for(
        self, frames: VehicleFrame | list[VehicleFrame], profile_name: str
    ) -> list[MatchResult]:
        """Convenience: ranked matches for a single profile."""
        if isinstance(frames, VehicleFrame):
            frames = [frames]
        profile = self._registry.get(profile_name)
        if profile is None:
            return []
        return sorted(
            (self.score(f, profile) for f in frames),
            key=lambda r: r.score,
            reverse=True,
        )


# ── Built-in buyer-profile scenes (the default registry) ──
# These encode the product's core theses. Each is a documented bundle of
# predicates the way the original kernel ships three built-in scenes.

def default_engine() -> ScoringEngine:
    """Build the engine with the built-in buyer profiles registered.

    Profiles encode the product's point of view:
      - budget-reliable:     cheap to buy, cheap to fix, proven
      - no-turbo-longevity:  simple NA engine, lasts 200k+, low repair cost
      - family-value:        safe, roomy, efficient, cheap to run
      - best-tco:            the absolute cheapest total cost of ownership
    """
    from valoric.kernel import predicates as p

    engine = ScoringEngine()

    engine.register(BuyerProfile(
        name="budget-reliable",
        description="Cheap to buy, cheap to fix, proven reliable — the sensible daily.",
        conditions=(
            p.under_budget_p,
            p.cheap_repair_p,
            p.reliable_p,
        ),
        boost=1.0,
    ))

    engine.register(BuyerProfile(
        name="no-turbo-longevity",
        description="Naturally aspirated simplicity that clears 200,000 km — no turbos, no drama.",
        conditions=(
            p.naturally_aspirated_p,
            p.lasts_200k_p,
            p.cheap_repair_p,
            p.low_failure_risk_p,
        ),
        boost=1.1,  # slight boost: this is the product's signature thesis
    ))

    engine.register(BuyerProfile(
        name="family-value",
        description="Room for the family, efficient, cheap to run, safe enough.",
        conditions=(
            p.family_size_p,
            p.fuel_efficient_p,
            p.cheap_annual_p,
            p.reliable_p,
        ),
        boost=1.0,
    ))

    engine.register(BuyerProfile(
        name="best-tco",
        description="The absolute lowest total cost of ownership over 150,000 km.",
        conditions=(
            p.low_tco_p,
            p.reliable_p,
            p.cheap_repair_p,
        ),
        boost=1.05,
    ))

    return engine

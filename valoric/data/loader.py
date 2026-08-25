"""Loader — turns raw seed dicts into frozen VehicleFrames.

The single function that constructs frames. Per the kernel contract, this is the
only place that builds VehicleFrame objects from raw data (mirrors
`compute-car-frame` in the original kernel). Everything downstream reads frames.
Keeping construction in one spot means validation, provenance tagging, and the
live-swap seam all live here too.
"""

from __future__ import annotations

from valoric.data.seed import SEED_VEHICLES
from valoric.kernel.frame import VehicleFrame


def load_seed() -> list[VehicleFrame]:
    """Materialize the seeded dataset as a list of frozen VehicleFrames.

    Validates that every required key is present (fail fast on a bad row) and
    freezes the tag set so every frame is fully immutable on return."""
    frames: list[VehicleFrame] = []
    import dataclasses
    required = {f.name for f in dataclasses.fields(VehicleFrame) if f.init} - {"tags"}
    for row in SEED_VEHICLES:
        missing = required - row.keys()
        if missing:
            raise ValueError(
                f"seed row {row.get('vehicle_id', '?')} missing fields: {missing}"
            )
        data = {k: (frozenset(v) if k == "tags" else v) for k, v in row.items()}
        frames.append(VehicleFrame(**data))
    return frames


def load_all() -> list[VehicleFrame]:
    """The dataset entry point. Today this is the seed; the live-swap seam.

    When marketplace / NHTSA feeds come online, this is the only function that
    changes — it merges seed + live and returns one frozen list. Downstream
    code never knows the difference."""
    return load_seed()

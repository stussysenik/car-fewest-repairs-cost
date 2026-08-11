"""Generative AI layer — one-step-ahead failure, handover, and deal-closing insights.

For a set of selected vehicles, produces the intelligence a great mechanic or
car-savvy friend would give you *before* you buy: what typically breaks and when,
what to check on the handover inspection, and which car closes the deal on total
cost. Backed by a Cerebras-hosted gemma model. Every function is a pure
(frame | list[frame]) -> str so the UI and the MCP server share one code path.

Graceful degradation: if there's no API key or the call fails, the layer falls
back to deterministic template insights derived from the frame's own failure
data. The product is always useful, online or offline.
"""

from __future__ import annotations

import os
from typing import Iterable

from valoric.kernel.frame import VehicleFrame


# ── Prompt scaffolding (the system prompt is the product's point of view) ──

SYSTEM_PROMPT = """You are the chief mechanic and buying concierge for Valoric
Car Intelligence, a data-first car search engine. You think one step ahead: you
specialize in predicting the common failure points, handover inspection checks,
and total-cost-of-ownership realities that buyers miss until it is too late.

Rules:
- Be specific: name the part, the typical failure mileage, and the repair cost.
- Prefer simple, naturally aspirated, proven engineering — flag turbo/complexity risk.
- Compare cars head-to-head on repair cost per 150,000 km and longevity.
- Be concise and decisive. No filler, no disclaimers, no "it depends".
- If data is missing, say what to inspect physically on handover."""


def _format_vehicle(frame: VehicleFrame) -> str:
    """Condense a frame into the compact vehicle brief the prompt consumes."""
    failures = ", ".join(frame.common_failure_points) or "none widely reported"
    return (
        f"- {frame.name} ({frame.engine_code} {frame.displacement_l}L "
        f"{frame.engine_type}, {frame.aspiration}, {frame.horsepower}hp, "
        f"{frame.drivetrain})\n"
        f"  Used price ${frame.typical_used_price:,} | reliability "
        f"{frame.reliability_score}/5 | life expectancy {frame.life_expectancy_km:,}km "
        f"| rated to 200k: {'yes' if frame.rated_to_200k else 'no'}\n"
        f"  Repair cost/150k km: ${frame.repair_cost_per_150k:,} | annual: "
        f"${frame.annual_repair_cost:,}\n"
        f"  Known failure points: {failures} (typically around "
        f"{frame.failure_mileage_typical:,}km)\n"
        f"  Standout features: {', '.join(frame.standout_features)}"
    )


# ── Online path: Cerebras → gemma ────────────────────────────────────────

def _call_llm(user_prompt: str) -> str | None:
    """Call the Cerebras-hosted model. Returns text or None on any failure.

    Kept isolated so the rest of the layer never touches SDK details. Reads the
    key from CEREBRAS_API_KEY (loaded from .env by the app)."""
    api_key = os.environ.get("CEREBRAS_API_KEY")
    if not api_key or api_key == "your-cerebras-key-here":
        return None
    try:
        from cerebras.cloud.sdk import Cerebras

        client = Cerebras(api_key=api_key)
        resp = client.chat.completions.create(
            model=os.environ.get("CEREBRAS_MODEL", "llama3.1-8b"),
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            max_tokens=900,
            temperature=0.4,
        )
        return resp.choices[0].message.content
    except Exception:
        # Offline / key error / model change — fall back to templates.
        return None


# ── Offline path: deterministic template insights ─────────────────────────

def _template_comparison(frames: list[VehicleFrame]) -> str:
    """Deterministic insight derived purely from frame data. No network needed.

    Mirrors what the LLM would surface, so the product is always useful. This is
    the Lean4-flavored guarantee: same frames -> same insight, always."""
    lines: list[str] = ["## Valoric buying intelligence (offline mode)\n"]
    ranked = sorted(frames, key=lambda f: f.total_cost_150k)
    best = ranked[0]
    lines.append(
        f"**Best total cost of ownership:** {best.name} — "
        f"${best.total_cost_150k:,} all-in over 150,000 km "
        f"(${best.typical_used_price:,} to buy + ${best.repair_cost_per_150k:,} repairs).\n"
    )
    for f in ranked:
        na = "naturally aspirated" if f.is_naturally_aspirated else f"{f.aspiration}"
        lines.append(f"### {f.name}")
        lines.append(
            f"- Powertrain: {f.engine_code} {f.displacement_l}L {f.engine_type}, "
            f"{na}, {f.drivetrain}. {'Simple, proven engineering.' if f.is_naturally_aspirated else 'Watch turbo/complexity risk.'}"
        )
        lines.append(
            f"- Longevity: {f.life_expectancy_km:,}km expected, "
            f"{'clears 200k km' if f.rated_to_200k else 'may not clear 200k km'}."
        )
        if f.common_failure_points:
            lines.append(
                f"- **One step ahead — typical failures:** "
                f"{', '.join(f.common_failure_points)} (often around "
                f"{f.failure_mileage_typical:,}km). Budget ~${f.repair_cost_per_150k:,} over 150k km."
            )
        lines.append(
            f"- **Handover check:** inspect for the above at "
            f"{f.failure_mileage_typical:,}km; verify major service "
            f"(~${f.major_service_cost:,}) is done.\n"
        )
    return "\n".join(lines)


# ── Public API (shared by UI and MCP server) ──────────────────────────────

def compare_vehicles(frames: Iterable[VehicleFrame]) -> str:
    """Head-to-head buying intelligence for 2-4 vehicles. The core product call."""
    frame_list = list(frames)
    if len(frame_list) < 2:
        return "Select at least two vehicles to compare."
    prompt = (
        "Compare these vehicles for a buyer who wants the cheapest, most reliable "
        "car over 150,000 km. For each: the one-step-ahead failure points, the "
        "handover inspection checklist, and the total cost reality. End with a "
        "single decisive recommendation.\n\n"
        + "\n".join(_format_vehicle(f) for f in frame_list)
    )
    return _call_llm(prompt) or _template_comparison(frame_list)


def predict_failures(frame: VehicleFrame) -> str:
    """Deep single-vehicle failure forecast — what breaks, when, how much."""
    prompt = (
        "Give me the one-step-ahead failure forecast for this vehicle: what "
        "typically breaks and at what mileage, what a pre-purchase inspection "
        "must check, and the realistic repair budget over 150,000 km.\n\n"
        + _format_vehicle(frame)
    )
    if online := _call_llm(prompt):
        return online
    # Template fallback
    fails = ", ".join(frame.common_failure_points) or "none widely reported"
    return (
        f"## Failure forecast — {frame.name}\n"
        f"- Powertrain: {frame.engine_code} {frame.displacement_l}L {frame.engine_type}, "
        f"{frame.aspiration}. {'Simple and proven — low engineering risk.' if frame.is_naturally_aspirated else f'{frame.aspiration} — monitor for turbo-specific failures.'}\n"
        f"- Known failures: {fails} (typically around {frame.failure_mileage_typical:,}km)\n"
        f"- Repair budget over 150,000 km: ${frame.repair_cost_per_150k:,} "
        f"(~${frame.annual_repair_cost:,}/yr), major service ~${frame.major_service_cost:,}\n"
        f"- Handover checklist: verify the above failure points, confirm timing/"
        f"major service history, and check for leaks at {frame.failure_mileage_typical:,}km.\n"
        f"- Longevity verdict: {frame.life_expectancy_km:,}km expected — "
        f"{'a 200,000 km+ car.' if frame.rated_to_200k else 'may fall short of 200,000 km.'}"
    )


def tco_breakdown(frame: VehicleFrame) -> str:
    """Total cost of ownership narrative over 150,000 km for one vehicle."""
    prompt = (
        "Give me a total cost of ownership breakdown over 150,000 km for this "
        "vehicle: purchase price, estimated repairs, major service, and the "
        "all-in cost per km. Be decisive about whether it is a smart buy.\n\n"
        + _format_vehicle(frame)
    )
    if online := _call_llm(prompt):
        return online
    total = frame.total_cost_150k
    per_km = total / 150000
    return (
        f"## Total cost of ownership — {frame.name}\n"
        f"- Purchase (typical used): ${frame.typical_used_price:,}\n"
        f"- Repairs over 150,000 km: ${frame.repair_cost_per_150k:,}\n"
        f"- Major service: ${frame.major_service_cost:,}\n"
        f"- **All-in over 150,000 km: ${total:,}** (~${per_km:.2f}/km)\n"
        f"- Verdict: {'excellent' if total < 20000 else 'solid' if total < 26000 else 'premium'} "
        f"value. {'Simple NA engineering keeps repair risk low.' if frame.is_naturally_aspirated else 'Factor in turbo/complexity repair risk.'}"
    )

"""MCP server — exposes the kernel's buying intelligence as tools for other agents.

This is the 'platform infrastructure' surface: an external Claude/Agent can query
our car intelligence the same way the UI does, via the Model Context Protocol.
Three tools:
  - compare_cars      : head-to-head buying intelligence for 2-4 vehicles
  - predict_failures  : one-step-ahead failure forecast for one vehicle
  - tco_150k          : total cost of ownership over 150,000 km

Tools accept vehicle_id strings, resolve them against the dataset, and delegate
to the same insights.py the UI uses — one code path, two consumers. Run with
`python -m valoric.mcp_server` (stdio transport, the MCP default).
"""

from __future__ import annotations

import sys
from typing import Any

from valoric.ai.insights import compare_vehicles, predict_failures, tco_breakdown
from valoric.data.loader import load_all
from valoric.kernel.frame import VehicleFrame


# ── Dataset index (vehicle_id -> frame) ──────────────────────────────────

def _index() -> dict[str, VehicleFrame]:
    return {f.vehicle_id: f for f in load_all()}


def _resolve(vehicle_id: str, index: dict[str, VehicleFrame]) -> VehicleFrame | None:
    return index.get(vehicle_id)


def _catalog(index: dict[str, VehicleFrame]) -> str:
    """Compact listing so an agent can discover what vehicle_ids exist."""
    lines = []
    for vid, f in index.items():
        lines.append(
            f"{vid}: {f.name} | ${f.typical_used_price:,} | "
            f"{f.aspiration} {f.engine_type} | repair/150k ${f.repair_cost_per_150k:,} "
            f"| reliability {f.reliability_score}/5"
        )
    return "\n".join(lines)


# ── Tool implementations ─────────────────────────────────────────────────

def tool_catalog() -> str:
    """List every vehicle available to the tools."""
    return _catalog(_index())


def tool_compare_cars(vehicle_ids: list[str]) -> str:
    """Compare 2-4 vehicles head-to-head on reliability, failure risk, and total cost."""
    index = _index()
    frames: list[VehicleFrame] = []
    missing: list[str] = []
    for vid in vehicle_ids:
        f = _resolve(vid, index)
        if f:
            frames.append(f)
        else:
            missing.append(vid)
    if missing:
        return f"Unknown vehicle_id(s): {missing}. Call tool_catalog() to list valid ids."
    return compare_vehicles(frames)


def tool_predict_failures(vehicle_id: str) -> str:
    """One-step-ahead failure forecast: what breaks, when, how much to budget."""
    f = _resolve(vehicle_id, _index())
    if not f:
        return f"Unknown vehicle_id: {vehicle_id}. Call tool_catalog() to list valid ids."
    return predict_failures(f)


def tool_tco_150k(vehicle_id: str) -> str:
    """Total cost of ownership over 150,000 km: purchase + repairs + service."""
    f = _resolve(vehicle_id, _index())
    if not f:
        return f"Unknown vehicle_id: {vehicle_id}. Call tool_catalog() to list valid ids."
    return tco_breakdown(f)


# ── MCP wiring (stdio) ───────────────────────────────────────────────────

def _serve() -> None:
    """Run the MCP server over stdio. One-shot request/response loop."""
    try:
        from mcp.server import Server
        from mcp.server.stdio import stdio_server
        from mcp.types import TextContent, Tool
    except ImportError:
        print(
            "mcp package not installed. Run: pip install mcp",
            file=sys.stderr,
        )
        sys.exit(1)

    import asyncio

    server: Server = Server("valoric-car-intelligence")

    @server.list_tools()
    async def list_tools() -> list[Tool]:
        return [
            Tool(
                name="catalog",
                description="List every vehicle available to the compare/predict/tco tools.",
                inputSchema={"type": "object", "properties": {}},
            ),
            Tool(
                name="compare_cars",
                description="Compare 2-4 vehicles head-to-head on reliability, failure risk, and total cost of ownership.",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "vehicle_ids": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "List of 2-4 vehicle_ids (see catalog).",
                        }
                    },
                    "required": ["vehicle_ids"],
                },
            ),
            Tool(
                name="predict_failures",
                description="One-step-ahead failure forecast for a vehicle: what breaks, when, repair budget.",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "vehicle_id": {"type": "string", "description": "A vehicle_id from catalog."}
                    },
                    "required": ["vehicle_id"],
                },
            ),
            Tool(
                name="tco_150k",
                description="Total cost of ownership over 150,000 km: purchase + repairs + service, all-in.",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "vehicle_id": {"type": "string", "description": "A vehicle_id from catalog."}
                    },
                    "required": ["vehicle_id"],
                },
            ),
        ]

    @server.call_tool()
    async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
        try:
            if name == "catalog":
                result = tool_catalog()
            elif name == "compare_cars":
                result = tool_compare_cars(arguments["vehicle_ids"])
            elif name == "predict_failures":
                result = tool_predict_failures(arguments["vehicle_id"])
            elif name == "tco_150k":
                result = tool_tco_150k(arguments["vehicle_id"])
            else:
                result = f"Unknown tool: {name}"
        except Exception as e:
            result = f"Error: {e}"
        return [TextContent(type="text", text=result)]

    async def run() -> None:
        async with stdio_server() as (read_stream, write_stream):
            await server.run(read_stream, write_stream, server.create_initialization_options())

    asyncio.run(run())


if __name__ == "__main__":
    _serve()

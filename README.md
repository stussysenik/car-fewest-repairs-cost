# Valoric Car Intelligence

A data-first car search and comparison engine built in the Valoric kernel style: every vehicle is reduced to an immutable snapshot (a `VehicleFrame`), run through composable pure predicates (no turbo, cheap repair, reliable past 200k km), and scored against buyer-profile scenes so a shopper sees not just specs but the *one-step-ahead* failure points, total repair cost per 150,000 km, and the deal-closing features that actually matter. Generative failure and handover insights come from a Cerebras-hosted gemma model, and the same intelligence is exposed to other agents through an MCP server (`compare_cars`, `predict_failures`, `tco_150k`), making the tool both a consumer-facing buying concierge and a piece of marketplace infrastructure.

## The kernel

```
raw car data → VehicleFrame (immutable snapshot) → composable predicates
  → match/score engine → ranked results + AI insights + MCP tools
```

The architecture mirrors the Valoric creative-OS kernel (`car-frame` → predicates → `match-scene` → action), translated from Common Lisp into a Python full-stack Reflex app, with the same Lean4-flavored discipline: immutable data in, pure functions, exhaustive matching, no hidden state.

## Quick start

```bash
pip install -r requirements.txt
cp .env.example .env        # add your CEREBRAS_API_KEY
reflex run                  # the buying-concierge UI
python -m valoric.mcp_server  # the MCP tools for agents
```

## What's here

| Path | Purpose |
|------|---------|
| `valoric/kernel/` | VehicleFrame, predicates, match engine — the exemplar core |
| `valoric/data/` | Seeded dataset + dummy layer, architected for live swap |
| `valoric/ai/` | Cerebras LLM client for one-step-ahead insights |
| `valoric/mcp_server.py` | MCP server exposing tools to other agents |
| `valoric/app.py` | Reflex full-stack UI (Tachyons, 100% responsive) |

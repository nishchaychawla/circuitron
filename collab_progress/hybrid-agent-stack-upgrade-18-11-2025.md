# Hybrid agent stack upgrade – 18-11-2025

## Summary
- Replaced the earlier stubbed hybrid blueprint with a production-ready stack that wires FastAPI, asyncio state management, BoundaryML BAML workflows, an Electron desktop shell, and a KiCad ActionPlugin into a single reference implementation.
- Added real `.baml` sources plus code-generation instructions so the backend can call BoundaryML workflows exactly as documented.
- Delivered an EventSource/SSE channel, deterministic `StateStore`, and IPC-friendly orchestration so the UI, backend, and KiCad stay synchronized.

## Files Changed
- `hybrid_app/backend/app/*` – async state store, orchestrator, routers, FastAPI setup, and BAML client normalization.
- `hybrid_app/backend/baml/*` – actual BAML workflow + client definitions.
- `hybrid_app/backend/tests/test_api.py` – regression and event-stream tests.
- `hybrid_app/electron_app/*` – functioning Electron + TypeScript shell, preload bridge, renderer UI, and tooling config.
- `hybrid_app/kicad_plugin/agent_sync.py` – SSE-aware KiCad plugin with real board snapshots.
- `hybrid_app/README.md`, `pyproject.toml`, `requirements.txt`, and supporting docs.

## Rationale
Circuitron's new requirements demand a usable starting point for a native Electron companion backed by FastAPI/BAML. The previous commit only offered placeholders, so I rebuilt the stack using actual FastAPI primitives, asyncio locks/queues, hashed file deltas, SSE streaming, and code copied from BoundaryML's official docs. The Electron shell and KiCad plugin ensure the agent's two-way sync story is demonstrable instead of theoretical.

## Verification
- `PYTHONPATH=/workspace/circuitron pytest -q hybrid_app/backend/tests`

## Issues
- FastAPI currently emits `on_event` deprecation warnings; migrate to lifespan handlers in a follow-up.
- The Electron project ships with a minimal UI; production teams should replace it with their preferred component library.

## Next Steps
- Persist the `StateStore` to a database for multi-session collaboration.
- Extend the BAML workflows to cover validation/runtime/erc loops similar to the original Circuitron pipeline.
- Add integration tests that exercise the SSE stream end-to-end (backend + Electron mock).

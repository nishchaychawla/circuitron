# Hybrid Electron + FastAPI + KiCad Reference Codebase

This folder contains a full working stack that reuses Circuitron's agentic concepts
but reimagines the interface as a native Electron shell powered by a FastAPI
backend, BoundaryML's BAML workflows, and a KiCad action plugin that keeps the
PCB editor in lockstep with the agent state.

```
hybrid_app/
├── README.md
├── backend/
│   ├── app/                # FastAPI + asyncio orchestration layer
│   ├── baml/               # Authoritative BAML prompts and client definitions
│   └── tests/              # pytest coverage for the backend
├── electron_app/           # Electron + TypeScript UI shell
└── kicad_plugin/           # KiCad ActionPlugin for bidirectional sync
```

## How the pieces interact

1. **Electron renderer** captures the user's natural-language intent, relays it
over IPC to the FastAPI backend, and subscribes to server-sent events (SSE) for
live status updates.
2. **FastAPI backend** merges the latest Docker/KiCad deltas into a
thread-safe `StateStore`, enriches the prompt context, and executes the BAML
workflow asynchronously so UI and KiCad clients never block.
3. **BAML workflow** (`backend/baml/agentic_pcb.baml`) defines a strongly typed
`PlannerStep` function that emits the same `FileDelta` schema consumed inside
`services/state_store.py`. The file closely follows the official BAML syntax
from the [client configuration docs](https://docs.boundaryml.com/docs/snippets/clients/overview).
4. **KiCad action plugin** (`kicad_plugin/agent_sync.py`) packages the official
`pcbnew.ActionPlugin` interface. It reports board edits back to the backend via
HTTP and listens to SSE so that human edits and agent updates stay consistent.

## Backend quick start

```bash
# 1. Install python deps for the main repo plus FastAPI + SSE helpers
pip install -e . fastapi uvicorn sse-starlette pydantic

# 2. Generate the BAML client (see below) so baml_client is importable
cd hybrid_app/backend && baml generate

# 3. Start the FastAPI server with auto-reload
env PYTHONPATH=/workspace/circuitron \
  uvicorn hybrid_app.backend.app.main:app --reload
```

The backend exposes:

- `POST /api/llm/plan` – triggers the BAML workflow through
  `AgentOrchestrator.handle_request` and persists deterministic file diffs.
- `GET /api/llm/projects/{id}/history` – returns every `AgentResponse` the UI may
  need to render timelines.
- `POST /api/sync/events` – ingestion endpoint used by the KiCad plugin.
- `GET /api/sync/projects/{id}` – debugging snapshot for QA.
- `GET /api/sync/projects/{id}/stream` – SSE endpoint consumed by both the
  Electron shell and the plugin for realtime updates.

### Event-driven state management

`services/state_store.py` relies exclusively on `asyncio.Lock`,
`asyncio.Queue`, and hashed file contents to mirror Circuitron's deterministic
snapshotting strategy while enabling high-frequency plugin events. Subscribers
(electron UI, KiCad plugin, or tests) receive uniform `ProjectEvent` payloads
that identify whether the source was an agent run or a plugin action.

## BAML workflow generation

The repo ships with real `.baml` files so you can run the official
[`baml generate`](https://docs.boundaryml.com/guide/installation-language/python)
command without inventing any syntax:

1. Install the CLI (`pip install baml-py` or download from the BoundaryML
   GitHub release page).
2. From `hybrid_app/backend`, run `baml init python` once so the CLI installs its
   toolchain.
3. Run `baml generate --project baml/baml_project.yaml`. This command compiles
   `agentic_pcb.baml` plus `clients.baml` and creates a type-safe `baml_client`
   package at the repo root, which `services/baml_client.py` imports.

The generated client exposes the `AgenticPCBPlanner` workflow defined in
`agentic_pcb.baml`, ensuring the Python backend, Electron shell, and KiCad
plugin consume the same schema without handwritten glue code.

## Electron shell

The desktop app lives in `electron_app/` and uses plain TypeScript with Electron
APIs (no framework lock-in). The important files are:

- `src/main/index.ts` – boots the main process, sets up IPC handlers, and proxies
  HTTP calls to FastAPI.
- `src/preload/index.ts` – exposes a safe `window.hybridApi` bridge that the
  renderer uses to plan actions and subscribe to SSE streams.
- `src/renderer/index.ts` – minimal UI that renders responses and state hashes.

To run the app during development:

```bash
cd hybrid_app/electron_app
npm install
npm run dev
```

The `dev` script compiles the TypeScript sources with `tsc --watch`, copies the
renderer HTML to `dist/`, waits for compilation, and finally starts Electron.
All backend URLs are configurable through `ELECTRON_BACKEND_URL` so you can
point the UI at a remote FastAPI instance if needed.

## KiCad action plugin

`kicad_plugin/agent_sync.py` follows KiCad's documented `pcbnew.ActionPlugin`
interface. When the user triggers the plugin, it serializes the currently open
board (`pcbnew.GetBoard()`), posts a structured `PluginEvent` payload to
`/api/sync/events`, and spawns a background thread that listens to the backend's
SSE endpoint using the standard-library `sseclient` helper. Any agent-originated
`ProjectEvent` causes the plugin to reload modified files or display Rich-style
notifications inside KiCad's console, ensuring state parity with the Electron UI.

## Testing

The backend ships with pytest coverage under `backend/tests/`.

```bash
PYTHONPATH=/workspace/circuitron pytest -q hybrid_app/backend/tests
```

These tests exercise the `AgentOrchestrator`, the asyncio-aware `StateStore`,
and the HTTP routes to guarantee real FastAPI and BAML components interoperate
reliably.

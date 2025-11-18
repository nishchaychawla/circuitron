# Hybrid Electron + FastAPI + KiCad Reference Codebase

This folder packages a reusable blueprint for building a two-way, agentic PCB design experience that combines:

* **Electron desktop UI** – drives the multi-agent workflow, surfaces natural-language corrections, and keeps humans in the loop.
* **FastAPI backend** – orchestrates BAML-powered agents, manages shared project state, and bridges IPC between the desktop shell and KiCad.
* **KiCad action plugin** – streams schematic/PCB deltas back to the backend and receives incremental updates generated in the sandboxed flow.

The implementation borrows the battle-tested concepts from Circuitron (agent stages, Docker-isolated SKiDL execution, MCP-backed RAG) but reshapes them into a hybrid desktop + plugin-friendly stack.

## Repository layout

```
hybrid_app/
├── README.md                     # You are here
├── backend/                      # FastAPI + BAML orchestration layer
│   ├── app/
│   │   ├── main.py               # FastAPI factory + router wiring
│   │   ├── models.py             # Pydantic contracts shared across transports
│   │   ├── dependencies.py       # IoC container for services/state
│   │   └── services/
│   │       ├── baml_client.py    # Thin wrapper around BoundaryML BAML workflows
│   │       ├── ipc.py            # Helpers for translating plugin deltas
│   │       └── state_store.py    # In-memory project + diff tracking
│   ├── routers/                  # Grouped API routes (LLM + sync)
│   └── tests/                    # pytest coverage for the backend HTTP surface
├── electron_app/                 # Minimal Electron + React shell
│   ├── package.json
│   ├── tsconfig.json
│   └── src/
│       ├── main/index.ts        # Electron main process, IPC wiring
│       ├── preload/index.ts     # Secure bridge exposed to renderer
│       └── renderer/App.tsx     # Example React UI that calls the backend
└── kicad_plugin/
    └── agent_sync.py            # KiCad action plugin that publishes events via IPC
```

## End-to-end flow

1. **User prompt** is typed into the Electron UI. The renderer forwards it through the preload bridge to the FastAPI backend.
2. **FastAPI** accepts the request, stores/update project context via `StateStore`, and calls the configured **BAML workflow** (see `baml_client.py`) to run the agent chain inspired by Circuitron’s pipeline.
3. The backend **persists incremental deltas** (container-generated artifacts, plugin-originated edits) so it can stream concise patches back to both the UI and KiCad.
4. A **KiCad action plugin** (`kicad_plugin/agent_sync.py`) runs inside the KiCad Python console. It publishes schematic/PCB events to the backend and subscribes to websocket pushes for agent-authored updates.
5. The desktop shell renders real-time status (planning, validation, runtime, ERC) while letting engineers approve/deny corrections—all without reloading the entire board every cycle.

## Development workflow

1. **Start dependencies** – Run the MCP + Supabase + Neo4j stack exactly as described in the main README so the backend can reuse the same RAG context.
2. **Backend** – `uvicorn hybrid_app.backend.app.main:app --reload`.
3. **Electron shell** – `cd hybrid_app/electron_app && npm install && npm run dev`.
4. **KiCad plugin** – Copy `kicad_plugin/agent_sync.py` into your KiCad user plugin directory (usually `~/.local/share/kicad/7.0/scripting/plugins/`). Configure the backend URL in the plugin constants and restart KiCad to enable it.

## Testing

Run backend tests from the repo root (they are included in the global pytest discovery scope):

```
pytest -q hybrid_app/backend/tests
```

The provided tests cover the LLM planning route and the IPC sync surface to guarantee that state mutations remain deterministic. Extend these tests as you implement more endpoints or plug in additional agents.

## Next steps

* Swap the placeholder UI with your production Electron interface (or reuse the React component as a starter template).
* Extend the BAML workflow definitions to mirror each Circuitron agent (planner, plan editor, validator, runtime corrector, ERC handler) and expose granular status updates to the desktop shell.
* Replace the in-memory `StateStore` with a persistent event store (Postgres or LiteFS) so multiple collaborators or future sessions can pick up the same project context.
* Wire the plugin IPC helpers into your Docker-isolated SKiDL execution so KiCad only reloads modified files, not entire projects, mirroring Circuitron’s hashed-diff approach.

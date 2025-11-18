"""Regression tests for the hybrid backend."""
from __future__ import annotations

import asyncio

try:  # pragma: no cover - prefer real FastAPI
    from fastapi.testclient import TestClient
except ImportError:  # pragma: no cover - offline fallback
    from hybrid_app.backend.app.stubs import TestClient

from hybrid_app.backend.app.main import create_app
from hybrid_app.backend.app.models import AgentRequest, AgentResponse, AgentStage, FileDelta
from hybrid_app.backend.app.orchestrator import AgentOrchestrator
from hybrid_app.backend.app.services.baml_client import InlineLLMClient
from hybrid_app.backend.app.services.state_store import StateStore


def test_plan_endpoint_returns_agent_message(monkeypatch) -> None:
    """Ensure the LLM endpoint returns the inline client output and updates hashes."""

    def _handler(request: AgentRequest) -> AgentResponse:
        return AgentResponse(
            project_id=request.project_id,
            message="ok",
            stage=AgentStage.PLANNING,
            changed_files=[FileDelta(path="board.kicad_pcb", contents="(kicad_pcb)")],
        )

    app = create_app()

    from hybrid_app.backend.app import dependencies

    store = StateStore()
    client = InlineLLMClient(_handler)
    orchestrator = AgentOrchestrator(store, client)
    monkeypatch.setattr(dependencies, "_STATE_STORE", store)
    monkeypatch.setattr(dependencies, "_LLM_CLIENT", client)
    monkeypatch.setattr(dependencies, "_ORCHESTRATOR", orchestrator)

    client_http = TestClient(app)
    response = client_http.post(
        "/api/llm/plan",
        json={"project_id": "demo", "prompt": "route usb", "context_snapshot": {}},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["project_id"] == "demo"
    assert data["changed_files"][0]["path"] == "board.kicad_pcb"


def test_plugin_event_snapshot(monkeypatch) -> None:
    """The sync route should accept plugin deltas and expose them via snapshots."""

    app = create_app()
    from hybrid_app.backend.app import dependencies

    store = StateStore()
    monkeypatch.setattr(dependencies, "_STATE_STORE", store)
    monkeypatch.setattr(dependencies, "_ORCHESTRATOR", AgentOrchestrator(store, InlineLLMClient(lambda req: AgentResponse(project_id=req.project_id, message="", changed_files=[]))))
    client = TestClient(app)
    payload = {
        "project_id": "demo",
        "event_type": "component_moved",
        "payload": {"ref": "U1", "x": 10, "y": 5},
    }
    ack = client.post("/api/sync/events", json=payload)
    assert ack.status_code == 200
    snapshot = client.get("/api/sync/projects/demo")
    assert snapshot.status_code == 200
    data = snapshot.json()
    assert data["project_id"] == "demo"
    assert data["deltas"][0]["payload"]["ref"] == "U1"


def test_state_store_streams_agent_events() -> None:
    """listen() should broadcast agent responses via asyncio queues."""

    async def _run() -> None:
        store = StateStore()
        response = AgentResponse(
            project_id="demo",
            message="synced",
            stage=AgentStage.VALIDATION,
            changed_files=[FileDelta(path="notes.md", contents="done")],
        )

        async def reader():
            async for event in store.listen("demo"):
                return event

        task = asyncio.create_task(reader())
        await asyncio.sleep(0)
        await store.apply_agent_response(response)
        event = await asyncio.wait_for(task, timeout=1)
        assert event.payload["stage"] == AgentStage.VALIDATION.value

    asyncio.run(_run())

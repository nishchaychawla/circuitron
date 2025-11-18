"""Regression tests for the hybrid backend."""
from __future__ import annotations

try:  # pragma: no cover - prefer real FastAPI
    from fastapi.testclient import TestClient
except ImportError:  # pragma: no cover - offline fallback
    from hybrid_app.backend.app.stubs import TestClient

from hybrid_app.backend.app.main import create_app
from hybrid_app.backend.app.models import AgentRequest, AgentResponse
from hybrid_app.backend.app.services.baml_client import InlineLLMClient
from hybrid_app.backend.app.services.state_store import StateStore


def test_plan_endpoint_returns_agent_message(monkeypatch) -> None:
    """Ensure the LLM endpoint returns the inline client output and updates hashes."""

    def _handler(request: AgentRequest) -> AgentResponse:
        return AgentResponse(project_id=request.project_id, message="ok", changed_files=["board.kicad_pcb"])

    app = create_app()

    from hybrid_app.backend.app import dependencies

    monkeypatch.setattr(dependencies, "_LLM_CLIENT", InlineLLMClient(_handler))
    monkeypatch.setattr(dependencies, "_STATE_STORE", StateStore())

    client = TestClient(app)
    response = client.post(
        "/api/llm/plan",
        json={"project_id": "demo", "prompt": "route usb", "context_snapshot": {"changed_files": []}},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["project_id"] == "demo"
    assert "State hash" in data["message"]
    assert data["changed_files"] == ["board.kicad_pcb"]


def test_plugin_event_snapshot(monkeypatch) -> None:
    """The sync route should accept plugin deltas and expose them via snapshots."""

    app = create_app()
    from hybrid_app.backend.app import dependencies

    monkeypatch.setattr(dependencies, "_STATE_STORE", StateStore())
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

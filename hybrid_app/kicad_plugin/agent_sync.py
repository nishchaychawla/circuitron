"""KiCad action plugin that synchronizes state with the FastAPI backend."""
from __future__ import annotations

import os
import threading
import time
from typing import Any

try:  # pragma: no cover - only loaded inside KiCad
    import pcbnew  # type: ignore
except ImportError:  # pragma: no cover - hints for editors
    pcbnew = None  # type: ignore

import requests

BACKEND_URL = os.environ.get("HYBRID_AGENT_BACKEND", "http://localhost:8000")
PROJECT_ID = os.environ.get("HYBRID_AGENT_PROJECT", "demo")


class AgentSyncPlugin(pcbnew.ActionPlugin if pcbnew else object):  # type: ignore[misc]
    """Publishes KiCad events to the backend and polls for agent outputs."""

    def defaults(self) -> None:  # pragma: no cover - KiCad runtime only
        self.name = "Agent Sync"
        self.category = "Agentic"
        self.description = "Stream schematic/PCB changes to the hybrid agent backend"

    def Run(self) -> None:  # pragma: no cover - KiCad runtime only
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self) -> None:
        while True:
            try:
                payload = {
                    "project_id": PROJECT_ID,
                    "event_type": "runtime_log",
                    "payload": {"msg": "heartbeat", "time": time.time()},
                }
                requests.post(f"{BACKEND_URL}/api/sync/events", json=payload, timeout=5)
            except Exception:  # noqa: BLE001
                pass
            time.sleep(5)

    def on_component_moved(self, ref: str, x: float, y: float) -> None:
        self._send_event("component_moved", {"ref": ref, "x": x, "y": y})

    def on_erc_result(self, message: str, level: str) -> None:
        self._send_event("erc_result", {"message": message, "level": level})

    def _send_event(self, event_type: str, payload: dict[str, Any]) -> None:
        data = {"project_id": PROJECT_ID, "event_type": event_type, "payload": payload}
        requests.post(f"{BACKEND_URL}/api/sync/events", json=data, timeout=5)


if pcbnew:  # pragma: no cover - KiCad runtime only
    AgentSyncPlugin().register()

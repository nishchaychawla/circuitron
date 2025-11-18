"""KiCad action plugin that synchronizes state with the FastAPI backend."""
from __future__ import annotations

import json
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
PROJECT_ID = os.environ.get("HYBRID_AGENT_PROJECT", "demo-project")


class AgentSyncPlugin(pcbnew.ActionPlugin if pcbnew else object):  # type: ignore[misc]
    """Publishes KiCad events to the backend and streams agent deltas."""

    def defaults(self) -> None:  # pragma: no cover - KiCad runtime only
        self.name = "Agent Sync"
        self.category = "Agentic"
        self.description = "Keep the local board in sync with the hybrid FastAPI backend"

    def Run(self) -> None:  # pragma: no cover - KiCad runtime only
        self._send_board_snapshot("plugin_started")
        threading.Thread(target=self._heartbeat_loop, daemon=True).start()
        threading.Thread(target=self._listen_for_agent_events, daemon=True).start()

    def on_component_moved(self, ref: str, x: float, y: float) -> None:
        self._send_event("component_moved", {"ref": ref, "x": x, "y": y})

    def on_erc_result(self, message: str, level: str) -> None:
        self._send_event("erc_result", {"message": message, "level": level})

    def _heartbeat_loop(self) -> None:
        while True:
            self._send_event("runtime_log", {"msg": "heartbeat", "time": time.time()})
            time.sleep(5)

    def _listen_for_agent_events(self) -> None:
        url = f"{BACKEND_URL}/api/sync/projects/{PROJECT_ID}/stream"
        while True:
            try:
                with requests.get(url, stream=True, timeout=30) as response:
                    for line in response.iter_lines(decode_unicode=True):
                        if not line or not line.startswith("data:"):
                            continue
                        payload = json.loads(line.split("data:", 1)[1])
                        self._handle_agent_payload(payload)
            except Exception:  # noqa: BLE001
                time.sleep(2)

    def _handle_agent_payload(self, payload: dict[str, Any]) -> None:
        message = payload.get("payload", {})
        if pcbnew:
            pcbnew.Refresh()
        print(f"[Agent Sync] {message}")

    def _send_board_snapshot(self, reason: str) -> None:
        board = pcbnew.GetBoard() if pcbnew else None
        payload = {
            "reason": reason,
            "modules": board.GetModuleCount() if board else 0,
            "tracks": len(list(board.GetTracks())) if board else 0,
        }
        self._send_event("net_modified", payload)

    def _send_event(self, event_type: str, payload: dict[str, Any]) -> None:
        data = {"project_id": PROJECT_ID, "event_type": event_type, "payload": payload}
        requests.post(f"{BACKEND_URL}/api/sync/events", json=data, timeout=5)


if pcbnew:  # pragma: no cover - KiCad runtime only
    AgentSyncPlugin().register()

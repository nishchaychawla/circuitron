"""Async project state tracker for diff-based synchronization."""
from __future__ import annotations

import asyncio
import hashlib
import json
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, AsyncIterator, Dict, List

from ..models import AgentResponse, PluginEvent, ProjectEvent, ProjectSnapshot


@dataclass
class ProjectRecord:
    """Tracks generated files, plugin deltas, and subscribers for a project."""

    files: Dict[str, str] = field(default_factory=dict)
    deltas: List[PluginEvent] = field(default_factory=list)
    history: List[AgentResponse] = field(default_factory=list)
    latest_hash: str = ""
    subscribers: List[asyncio.Queue[ProjectEvent]] = field(default_factory=list)


class StateStore:
    """Async-safe store that mirrors Circuitron's hashed diff semantics."""

    def __init__(self) -> None:
        self._projects: Dict[str, ProjectRecord] = defaultdict(ProjectRecord)
        self._lock = asyncio.Lock()

    async def apply_agent_response(self, response: AgentResponse) -> str:
        """Persist a BAML response and notify subscribers."""

        async with self._lock:
            record = self._projects[response.project_id]
            for delta in response.changed_files:
                record.files[delta.path] = delta.contents
            record.history.append(response)
            record.latest_hash = self._compute_hash(record)
            event = ProjectEvent(
                project_id=response.project_id,
                source="agent",
                payload={
                    "stage": response.stage.value,
                    "message": response.message,
                    "changed_files": [delta.path for delta in response.changed_files],
                    "state_hash": record.latest_hash,
                },
            )
            subscribers = list(record.subscribers)
        self._publish(subscribers, event)
        return record.latest_hash

    async def append_plugin_event(self, event: PluginEvent) -> str:
        """Store plugin-originated deltas and alert listeners."""

        async with self._lock:
            record = self._projects[event.project_id]
            record.deltas.append(event)
            record.latest_hash = self._compute_hash(record, seed=event.ts.isoformat())
            payload = ProjectEvent(
                project_id=event.project_id,
                source="plugin",
                payload=event.model_dump(mode="json"),
            )
            subscribers = list(record.subscribers)
        self._publish(subscribers, payload)
        return record.latest_hash

    async def snapshot(self, project_id: str) -> ProjectSnapshot:
        async with self._lock:
            record = self._projects[project_id]
            return ProjectSnapshot(
                project_id=project_id,
                deltas=list(record.deltas),
                files=dict(record.files),
                agent_history=list(record.history),
            )

    async def build_context(self, project_id: str, overrides: dict[str, Any] | None = None) -> dict[str, Any]:
        async with self._lock:
            record = self._projects[project_id]
            context: dict[str, Any] = {
                "latest_files": dict(record.files),
                "recent_plugin_events": [
                    {"event_type": event.event_type, "payload": json.dumps(event.payload, default=str)}
                    for event in record.deltas[-25:]
                ],
                "last_agent_message": record.history[-1].message if record.history else None,
            }
        if overrides:
            context.update(overrides)
        return context

    async def listen(self, project_id: str) -> AsyncIterator[ProjectEvent]:
        queue: asyncio.Queue[ProjectEvent] = asyncio.Queue()
        async with self._lock:
            record = self._projects[project_id]
            record.subscribers.append(queue)
        try:
            while True:
                event = await queue.get()
                yield event
        finally:
            async with self._lock:
                record = self._projects.get(project_id)
                if record and queue in record.subscribers:
                    record.subscribers.remove(queue)

    async def close(self) -> None:
        async with self._lock:
            self._projects.clear()

    def _compute_hash(self, record: ProjectRecord, seed: str = "") -> str:
        digest = hashlib.sha256(seed.encode("utf-8"))
        for path in sorted(record.files):
            digest.update(path.encode("utf-8"))
            digest.update(record.files[path].encode("utf-8"))
        if record.deltas:
            digest.update(record.deltas[-1].ts.isoformat().encode("utf-8"))
        return digest.hexdigest()

    def _publish(
        self,
        subscribers: List[asyncio.Queue[ProjectEvent]],
        event: ProjectEvent,
    ) -> None:
        for queue in subscribers:
            queue.put_nowait(event)

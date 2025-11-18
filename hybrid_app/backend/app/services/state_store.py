"""In-memory project state tracker for diff-based synchronization."""
from __future__ import annotations

import hashlib
from collections import defaultdict
from dataclasses import dataclass, field
from threading import RLock
from typing import Dict, List

from ..models import PluginEvent, ProjectSnapshot


@dataclass
class ProjectRecord:
    """Tracks generated files and plugin deltas for a single project."""

    files: Dict[str, str] = field(default_factory=dict)
    deltas: List[PluginEvent] = field(default_factory=list)
    latest_hash: str = ""


class StateStore:
    """Thread-safe store that mimics Circuitron's hashed diff outputs."""

    def __init__(self) -> None:
        self._projects: Dict[str, ProjectRecord] = defaultdict(ProjectRecord)
        self._lock = RLock()

    def apply_agent_delta(self, project_id: str, changed_files: Dict[str, str]) -> str:
        """Persist file contents and recompute the aggregate hash."""

        with self._lock:
            record = self._projects[project_id]
            record.files.update(changed_files)
            digest = hashlib.sha256()
            for path in sorted(record.files):
                digest.update(path.encode("utf-8"))
                digest.update(record.files[path].encode("utf-8"))
            record.latest_hash = digest.hexdigest()
            return record.latest_hash

    def append_plugin_event(self, event: PluginEvent) -> str:
        """Store plugin-originated deltas for later inspection."""

        with self._lock:
            record = self._projects[event.project_id]
            record.deltas.append(event)
            digest = hashlib.sha256((event.ts.isoformat() + record.latest_hash).encode("utf-8"))
            record.latest_hash = digest.hexdigest()
            return record.latest_hash

    def snapshot(self, project_id: str) -> ProjectSnapshot:
        with self._lock:
            record = self._projects[project_id]
            return ProjectSnapshot(
                project_id=project_id,
                deltas=list(record.deltas),
                files=dict(record.files),
            )

    def close(self) -> None:
        with self._lock:
            self._projects.clear()

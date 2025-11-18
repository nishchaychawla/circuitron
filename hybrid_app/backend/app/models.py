"""Pydantic models shared by the backend, Electron shell, and KiCad plugin."""
from __future__ import annotations

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field


class AgentStage(str, Enum):
    """Enumerates the major orchestration stages borrowed from Circuitron."""

    PLANNING = "planning"
    VALIDATION = "validation"
    RUNTIME = "runtime"
    ERC = "erc"


class FileDelta(BaseModel):
    """Represents a single generated or updated file."""

    path: str
    contents: str = Field(..., description="Full text contents for deterministic diffing")


class AgentRequest(BaseModel):
    """Payload received from the Electron UI when the user provides intent."""

    project_id: str = Field(..., description="Stable identifier for the active KiCad project")
    prompt: str = Field(..., description="Natural-language goal or correction request")
    context_snapshot: dict[str, Any] | None = Field(
        default=None,
        description="Optional subset of plan/runtime/doc outputs the UI already has",
    )


class AgentResponse(BaseModel):
    """Summarizes the LLM/BAML output and resulting incremental updates."""

    project_id: str
    message: str = Field(..., description="Agent-authored response rendered in the UI")
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    stage: AgentStage = Field(default=AgentStage.PLANNING)
    changed_files: list[FileDelta] = Field(
        default_factory=list,
        description="Generated assets captured via Docker snapshotting",
    )


class PluginEvent(BaseModel):
    """Minimal schema for KiCad plugin deltas transmitted over IPC."""

    project_id: str
    event_type: Literal[
        "component_added",
        "component_moved",
        "net_modified",
        "erc_result",
        "runtime_log",
    ]
    payload: dict[str, str | float | int]
    ts: datetime = Field(default_factory=datetime.utcnow)


class SyncAck(BaseModel):
    """Return type for plugin sync endpoints."""

    project_id: str
    event_count: int
    latest_hash: str


class ProjectSnapshot(BaseModel):
    """Aggregated view of project state for UI polling/debugging."""

    project_id: str
    deltas: list[PluginEvent]
    files: dict[str, str]
    agent_history: list[AgentResponse]


class ProjectEvent(BaseModel):
    """SSE payload broadcast to both the Electron UI and KiCad plugin."""

    project_id: str
    source: Literal["agent", "plugin"]
    payload: dict[str, Any]
    ts: datetime = Field(default_factory=datetime.utcnow)

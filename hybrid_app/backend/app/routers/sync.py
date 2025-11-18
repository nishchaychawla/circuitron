"""Routes that coordinate plugin IPC and state inspection."""
from __future__ import annotations

from ..dependencies import get_state_store
from ..http import APIRouter, Depends
from ..models import PluginEvent, ProjectSnapshot, SyncAck
from ..services.state_store import StateStore

router = APIRouter(tags=["sync"])


@router.post("/sync/events", response_model=SyncAck)
async def ingest_plugin_event(
    payload: PluginEvent,
    store: StateStore = Depends(get_state_store),
) -> SyncAck:
    """Receive a delta from the KiCad plugin and update the snapshot."""

    latest_hash = store.append_plugin_event(payload)
    return SyncAck(project_id=payload.project_id, event_count=len(store.snapshot(payload.project_id).deltas), latest_hash=latest_hash)


@router.get("/sync/projects/{project_id}", response_model=ProjectSnapshot)
async def get_snapshot(project_id: str, store: StateStore = Depends(get_state_store)) -> ProjectSnapshot:
    """Allow the UI to fetch the current project view for debugging."""

    return store.snapshot(project_id)

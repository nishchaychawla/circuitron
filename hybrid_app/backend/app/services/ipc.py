"""Utilities for communicating with the KiCad plugin via IPC."""
from __future__ import annotations

from typing import Iterable

from ..models import PluginEvent


def summarize_events(events: Iterable[PluginEvent]) -> str:
    """Condense plugin events for display/logging."""

    chunks = []
    for event in events:
        chunks.append(f"[{event.event_type}] payload={event.payload}")
    return " | ".join(chunks)

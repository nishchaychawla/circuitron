"""Dependency wiring for the FastAPI application."""
from __future__ import annotations

from .http import Depends, FastAPI
from .services.baml_client import BamlLLMClient
from .services.state_store import StateStore

_STATE_STORE: StateStore = StateStore()
_LLM_CLIENT: BamlLLMClient = BamlLLMClient()


def configure_dependencies(app: FastAPI) -> None:
    """Attach shutdown hooks so tests can create lightweight apps."""

    @app.on_event("shutdown")
    async def _shutdown() -> None:  # pragma: no cover - event wiring
        _STATE_STORE.close()


def get_state_store() -> StateStore:
    return _STATE_STORE


def get_llm_client(store: StateStore = Depends(get_state_store)) -> BamlLLMClient:
    del store
    return _LLM_CLIENT

"""Agentic workflow coordinator that glues BAML outputs to stored state."""
from __future__ import annotations

from .models import AgentRequest, AgentResponse
from .services.baml_client import BamlLLMClient
from .services.state_store import StateStore


class AgentOrchestrator:
    """Runs the BoundaryML workflow and persists deterministic diffs."""

    def __init__(self, state_store: StateStore, llm_client: BamlLLMClient) -> None:
        self._store = state_store
        self._llm = llm_client

    async def handle_request(self, payload: AgentRequest) -> AgentResponse:
        """Enrich the prompt with the latest context and execute the workflow."""

        context = await self._store.build_context(payload.project_id, payload.context_snapshot)
        enriched = payload.model_copy(update={"context_snapshot": context})
        response = await self._llm.run(enriched)
        await self._store.apply_agent_response(response)
        return response

    async def history(self, project_id: str) -> list[AgentResponse]:
        """Expose the accumulated agent responses for UI debugging."""

        snapshot = await self._store.snapshot(project_id)
        return snapshot.agent_history

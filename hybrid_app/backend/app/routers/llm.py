"""Routes responsible for orchestrating BAML workflows."""
from __future__ import annotations

from ..dependencies import get_llm_client, get_state_store
from ..http import APIRouter, Depends
from ..models import AgentRequest, AgentResponse
from ..services.state_store import StateStore
from ..services.baml_client import BamlLLMClient

router = APIRouter(tags=["llm"])


@router.post("/llm/plan", response_model=AgentResponse)
async def plan_next_action(
    payload: AgentRequest,
    llm_client: BamlLLMClient = Depends(get_llm_client),
    state_store: StateStore = Depends(get_state_store),
) -> AgentResponse:
    """Trigger the configured BAML workflow and persist returned files."""

    response = await llm_client.run(payload)
    new_hash = state_store.apply_agent_delta(payload.project_id, {path: "" for path in response.changed_files})
    response.message += f"\nState hash: {new_hash}"
    return response

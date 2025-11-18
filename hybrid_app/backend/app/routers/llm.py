"""Routes responsible for orchestrating BAML workflows."""
from __future__ import annotations

from ..dependencies import get_orchestrator
from ..http import APIRouter, Depends
from ..models import AgentRequest, AgentResponse
from ..orchestrator import AgentOrchestrator

router = APIRouter(tags=["llm"])


@router.post("/llm/plan", response_model=AgentResponse)
async def plan_next_action(
    payload: AgentRequest,
    orchestrator: AgentOrchestrator = Depends(get_orchestrator),
) -> AgentResponse:
    """Trigger the configured BAML workflow and persist returned files."""

    return await orchestrator.handle_request(payload)


@router.get("/llm/projects/{project_id}/history", response_model=list[AgentResponse])
async def get_history(
    project_id: str,
    orchestrator: AgentOrchestrator = Depends(get_orchestrator),
) -> list[AgentResponse]:
    """Expose the accumulated responses for the desktop UI."""

    return await orchestrator.history(project_id)

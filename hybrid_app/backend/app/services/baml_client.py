"""BoundaryML BAML integration helpers."""
from __future__ import annotations

import inspect
from typing import Any, Awaitable, Callable, Protocol

from ..models import AgentRequest, AgentResponse, AgentStage, FileDelta

try:  # pragma: no cover - optional dependency
    from baml_client import client as default_baml_client
except ImportError:  # pragma: no cover - fallback when BAML is not installed
    default_baml_client = None  # type: ignore[assignment]


class WorkflowCallable(Protocol):
    """Protocol describing a generated BAML workflow."""

    def __call__(self, *, prompt: str, context: dict[str, Any] | None) -> Awaitable[str] | str:  # pragma: no cover - protocol
        ...


class BamlLLMClient:
    """Minimal façade around a BAML workflow used for agent planning."""

    def __init__(self, workflow_name: str = "agentic_pcb_planner", client: Any | None = default_baml_client) -> None:
        self._client = client
        self._workflow_name = workflow_name

    async def run(self, request: AgentRequest) -> AgentResponse:
        """Execute the configured workflow and normalize the result."""

        if self._client is None:
            raise RuntimeError(
                "BAML client is not configured. Run `baml generate` and ensure `baml_client` is importable."
            )
        workflow = self._resolve_workflow()
        result = workflow(prompt=request.prompt, context=request.context_snapshot)
        if inspect.isawaitable(result):
            message = await result  # type: ignore[assignment]
        else:
            message = result
        normalized = self._normalize_output(message)
        return AgentResponse(
            project_id=request.project_id,
            message=normalized["message"],
            stage=normalized["stage"],
            changed_files=normalized["files"],
        )

    def _normalize_output(self, raw: object) -> dict[str, object]:
        if isinstance(raw, AgentResponse):
            return {
                "message": raw.message,
                "stage": raw.stage,
                "files": raw.changed_files,
            }
        if isinstance(raw, dict):
            files = [FileDelta(**item) for item in raw.get("files", [])]
            stage = AgentStage(raw.get("stage", AgentStage.PLANNING))
            return {"message": str(raw.get("message", "")), "stage": stage, "files": files}
        return {"message": str(raw), "stage": AgentStage.PLANNING, "files": []}

    def _resolve_workflow(self) -> WorkflowCallable:
        try:
            workflow: WorkflowCallable = getattr(self._client, self._workflow_name)
        except AttributeError as exc:  # pragma: no cover - configuration error
            raise RuntimeError(f"Workflow `{self._workflow_name}` not found in generated BAML client") from exc
        return workflow


class InlineLLMClient(BamlLLMClient):
    """Test-only client that bypasses BAML and executes a provided callable."""

    def __init__(self, handler: Callable[[AgentRequest], AgentResponse]) -> None:
        self._handler = handler

    async def run(self, request: AgentRequest) -> AgentResponse:  # type: ignore[override]
        return self._handler(request)

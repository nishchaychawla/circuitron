"""FastAPI entrypoint for the hybrid agent backend."""
from __future__ import annotations

from .dependencies import configure_dependencies
from .http import FastAPI
from .routers import llm, sync


def create_app() -> FastAPI:
    """Build and configure the FastAPI application."""
    app = FastAPI(
        title="Hybrid Agent Backend",
        description=(
            "Stateful orchestration layer that bridges the Electron UI, "
            "BoundaryML BAML workflows, and KiCad action plugins."
        ),
        version="0.1.0",
    )
    configure_dependencies(app)
    app.include_router(llm.router, prefix="/api")
    app.include_router(sync.router, prefix="/api")
    return app


app = create_app()

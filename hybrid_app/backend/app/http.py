"""Import helper that falls back to lightweight FastAPI stubs when the dependency is unavailable."""
from __future__ import annotations

try:  # pragma: no cover - prefer the real FastAPI
    from fastapi import APIRouter, Depends, FastAPI  # type: ignore
except ImportError:  # pragma: no cover - executed in offline sandboxes
    from .stubs import APIRouter, Depends, FastAPI  # type: ignore

__all__ = ["APIRouter", "Depends", "FastAPI"]

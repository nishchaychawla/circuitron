"""Extremely small FastAPI-compatible shims for offline test environments."""
from __future__ import annotations

import inspect
import re
import asyncio
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, get_type_hints

from pydantic import BaseModel


class Depends:
    """Mimics `fastapi.Depends` by storing a dependency callable."""

    def __init__(self, dependency: Callable[[], Any]) -> None:
        self.dependency = dependency


@dataclass
class Route:
    path: str
    method: str
    handler: Callable[..., Any]


class APIRouter:
    """Subset of FastAPI's APIRouter used by the backend."""

    def __init__(self, tags: Optional[List[str]] = None) -> None:
        self.tags = tags or []
        self.routes: List[Route] = []

    def post(self, path: str, response_model: Any | None = None) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        return self._register("POST", path)

    def get(self, path: str, response_model: Any | None = None) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        return self._register("GET", path)

    def _register(self, method: str, path: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
            self.routes.append(Route(path=path, method=method, handler=func))
            return func

        return decorator


class FastAPI:
    """Super-lightweight FastAPI stand-in used for unit tests."""

    def __init__(self, **_: Any) -> None:
        self.routes: List[Route] = []
        self._shutdown_handlers: List[Callable[[], Any]] = []

    def include_router(self, router: APIRouter, prefix: str = "") -> None:
        for route in router.routes:
            self.routes.append(Route(path=prefix + route.path, method=route.method, handler=route.handler))

    def on_event(self, event: str) -> Callable[[Callable[[], Any]], Callable[[], Any]]:
        if event != "shutdown":
            raise NotImplementedError("Only shutdown events are supported in the stub")

        def decorator(func: Callable[[], Any]) -> Callable[[], Any]:
            self._shutdown_handlers.append(func)
            return func

        return decorator


class Response:
    def __init__(self, status_code: int, data: Any) -> None:
        self.status_code = status_code
        self._data = data

    def json(self) -> Any:
        return self._data


class TestClient:
    """Tiny analogue of `fastapi.testclient.TestClient`."""

    __test__ = False  # pytest should not treat this as a test case

    def __init__(self, app: FastAPI) -> None:
        self._app = app

    def post(self, path: str, json: Dict[str, Any]) -> Response:
        return self._dispatch("POST", path, body=json)

    def get(self, path: str) -> Response:
        return self._dispatch("GET", path)

    def _dispatch(self, method: str, path: str, body: Dict[str, Any] | None = None) -> Response:
        for route in self._app.routes:
            pattern = re.sub(r"{(.*?)}", r"(?P<\1>[^/]+)", route.path)
            match = re.fullmatch(pattern, path)
            if match and route.method == method:
                kwargs = match.groupdict()
                result = self._invoke(route.handler, body or {}, kwargs)
                data = self._serialize(result)
                return Response(200, data)
        raise ValueError(f"Route {method} {path} not found")

    def _invoke(self, handler: Callable[..., Any], body: Dict[str, Any], path_params: Dict[str, Any]) -> Any:
        signature = inspect.signature(handler)
        hints = get_type_hints(handler)
        kwargs: Dict[str, Any] = {}
        for name, parameter in signature.parameters.items():
            if isinstance(parameter.default, Depends):
                kwargs[name] = parameter.default.dependency()
            else:
                annotation = hints.get(name)
                if annotation and isinstance(annotation, type) and isinstance(body, dict) and issubclass(annotation, BaseModel):
                    kwargs[name] = annotation(**body)
                elif name in path_params:
                    kwargs[name] = path_params[name]
                else:
                    kwargs[name] = body.get(name)
        result = handler(**kwargs)
        if inspect.iscoroutine(result):
            return asyncio.run(result)
        return result

    def _serialize(self, value: Any) -> Any:
        if isinstance(value, BaseModel):
            return value.model_dump()
        if isinstance(value, list):
            return [self._serialize(item) for item in value]
        return value

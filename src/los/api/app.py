"""The API application: one route for each operation (architecture section 13.2). It holds no logic."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from pathlib import Path

from fastapi import APIRouter, FastAPI, Request
from fastapi.responses import JSONResponse

from los.operations import (
    BadRequest,
    Operation,
    all_operations,
    call_operation,
    error_outcome,
    open_session,
    parse_body,
)

PREFIX = "/api/v1"
USER_HEADER = "X-LOS-User"


def _description(op: Operation) -> str:
    roles = "no user needed" if op.public else ", ".join(op.roles) or "any user"
    body = ", ".join(f"{key}: {kind}" for key, kind in op.body.items()) or "none"
    return f"{op.summary}. Roles: {roles}. Body fields: {body}."


def _endpoint(op: Operation, db_path, reference_dir) -> Callable[[Request], Awaitable[JSONResponse]]:
    async def endpoint(request: Request) -> JSONResponse:
        body: dict = {}
        if op.method == "POST":
            text = (await request.body()).decode("utf-8", errors="replace").strip()
            if text:
                try:
                    body = parse_body(text)
                except BadRequest as error:
                    refusal = error_outcome(400, "bad_request", error.message, fields={})
                    return JSONResponse(refusal.data, status_code=refusal.status)
        with open_session(db_path, reference_dir) as session:
            outcome = call_operation(
                session,
                request.headers.get(USER_HEADER),
                op.name,
                path=dict(request.path_params),
                query=dict(request.query_params),
                body=body,
            )
        return JSONResponse(outcome.data, status_code=outcome.status)

    return endpoint


def api_router(db_path: str | Path | None = None, reference_dir: str | Path | None = None) -> APIRouter:
    """Make the router with one route for each operation, below `/api/v1`."""
    router = APIRouter(prefix=PREFIX)
    for op in all_operations():
        router.add_api_route(
            op.path,
            _endpoint(op, db_path, reference_dir),
            methods=[op.method],
            operation_id=op.name,
            summary=op.summary,
            description=_description(op),
            name=op.name,
        )
    return router


def create_api_app(db_path: str | Path | None = None, reference_dir: str | Path | None = None) -> FastAPI:
    """Make the headless application: the router and nothing else."""
    app = FastAPI(title="LOS API", docs_url=None, redoc_url=None, openapi_url=f"{PREFIX}/openapi.json")
    app.include_router(api_router(db_path, reference_dir))
    return app

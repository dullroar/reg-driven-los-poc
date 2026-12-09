"""The web application: the screens and, on the same port, the API (architecture section 13.3)."""

from __future__ import annotations

import importlib
import os
import pkgutil
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from los.api.app import api_router
from los.operations import call_operation, open_session
from los.web import routes
from los.web.deps import role_message

# The place of an entry with no number. Such entries keep the order of their modules.
NAV_ORDER = 100


def _collect_nav(modules) -> list[tuple[str, str, tuple[str, ...], str, int]]:
    """Read `NAV` of each route module: `(label, path, roles)`, then an optional text and an optional number
    for the order."""
    entries = []
    for module in modules:
        for entry in getattr(module, "NAV", []):
            label, path, roles, *rest = entry
            text = rest[0] if rest else ""
            order = rest[1] if len(rest) > 1 else NAV_ORDER
            entries.append((label, path, tuple(roles), text, order))
    return entries


def create_app(db_path: str | Path | None = None, reference_dir: str | Path | None = None) -> FastAPI:
    """Make the application. It finds each module of `los.web.routes` and includes its `router`."""
    app = FastAPI(title="LOS", docs_url=None, redoc_url=None, openapi_url=None)
    app.state.db_path = db_path
    app.state.reference_dir = reference_dir
    # The folder of the job aids. A relative path starts at the working folder of the start.
    app.state.docs_dir = Path(os.environ.get("LOS_DOCS_DIR") or "docs/job-aids").resolve()
    modules = [
        importlib.import_module(f"{routes.__name__}.{info.name}")
        for info in sorted(pkgutil.iter_modules(routes.__path__), key=lambda item: item.name)
    ]
    for module in modules:
        router = getattr(module, "router", None)
        if router is not None:
            app.include_router(router)
    app.state.nav = _collect_nav(modules)
    app.mount("/static", StaticFiles(directory=str(Path(__file__).parent / "static")), name="static")
    app.include_router(api_router(db_path, reference_dir))

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, error: HTTPException):
        if error.status_code == 303:
            location = error.headers["Location"]
            # A person with no sign-in goes to the start page, which offers each role.
            return RedirectResponse("/start" if location == "/sign-in" else location, status_code=303)
        message = str(error.detail)
        code = error.status_code
        if code == 403:
            with open_session(db_path, reference_dir) as session:
                roles = call_operation(session, None, "system.roles")
            message = role_message(message, roles.data["items"])
        page = (
            f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Error {code}</title>'
            f'<link rel="stylesheet" href="/static/los.css"></head><body><main><h1>Error {code}</h1>'
            f'<p>{_escape(message)}</p><p><a href="/">Go to the home page</a></p></main></body></html>'
        )
        return HTMLResponse(page, status_code=error.status_code)

    return app


def _escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

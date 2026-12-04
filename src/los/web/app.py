"""The web application: the screens and, on the same port, the API (architecture section 13.3)."""

from __future__ import annotations

import importlib
import pkgutil
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from los.api.app import api_router
from los.web import routes


def _collect_nav(modules) -> list[tuple[str, str, tuple[str, ...], str]]:
    """Read `NAV` of each route module: `(label, path, roles)` or `(label, path, roles, text)`."""
    entries = []
    for module in modules:
        for entry in getattr(module, "NAV", []):
            label, path, roles, *rest = entry
            entries.append((label, path, tuple(roles), rest[0] if rest else ""))
    return entries


def create_app(db_path: str | Path | None = None, reference_dir: str | Path | None = None) -> FastAPI:
    """Make the application. It finds each module of `los.web.routes` and includes its `router`."""
    app = FastAPI(title="LOS", docs_url=None, redoc_url=None, openapi_url=None)
    app.state.db_path = db_path
    app.state.reference_dir = reference_dir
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
            return RedirectResponse(error.headers["Location"], status_code=303)
        message = str(error.detail)
        code = error.status_code
        page = f"<!doctype html><title>Error {code}</title><h1>Error {code}</h1><p>{_escape(message)}</p>"
        return HTMLResponse(page, status_code=error.status_code)

    return app


def _escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

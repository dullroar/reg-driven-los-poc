"""Sign-in, sign-out, the landing page and the health check."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Form, Request
from fastapi.responses import JSONResponse

from los.web.deps import COOKIE, SessionDep, UserDep, error_context, navigation, operate, redirect, render, sign

router = APIRouter()
NAV = [("Home", "/", [], "The landing page with the list of pages.")]


@router.get("/sign-in")
async def sign_in_page(request: Request, _session: SessionDep):
    users = operate(request, "users.list")
    return render(request, "home/sign_in.html", users=users.data.get("items", []) if users.ok else [])


@router.post("/sign-in")
async def sign_in(request: Request, _session: SessionDep, user_id: Annotated[str, Form()] = ""):
    outcome = operate(request, "users.get", path={"user_id": user_id})
    if not outcome.ok:
        users = operate(request, "users.list")
        return render(
            request,
            "home/sign_in.html",
            status_code=outcome.status,
            error=error_context(outcome),
            users=users.data.get("items", []) if users.ok else [],
        )
    response = redirect("/")
    response.set_cookie(COOKIE, sign(outcome.data["user_id"]), httponly=True, samesite="lax")
    return response


@router.post("/sign-out")
@router.get("/sign-out")
async def sign_out():
    response = redirect("/sign-in")
    response.delete_cookie(COOKIE)
    return response


@router.get("/")
async def landing(request: Request, user: UserDep):
    return render(request, "home/index.html", entries=navigation(request, user))


@router.get("/healthz")
async def healthz(request: Request, _session: SessionDep):
    outcome = operate(request, "system.health")
    return JSONResponse(outcome.data, status_code=outcome.status)

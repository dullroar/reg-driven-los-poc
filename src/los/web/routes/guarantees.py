"""Read documented guarantees on the application overview."""

from fastapi import Request

from los.web.deps import operate


def guarantees_panel(request: Request, application_id: str) -> dict:
    result = operate(request, "guarantees.list", path={"application_id": application_id})
    return {"available": result.ok, "items": result.data.get("items", []) if result.ok else []}


PANELS = {"25_guarantees.html": guarantees_panel}

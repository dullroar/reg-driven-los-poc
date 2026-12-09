"""The Swagger page of the API. It needs no sign-in: the reader chooses the acting user on the page."""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

from los.api.openapi import SWAGGER_PAGE

router = APIRouter()


@router.get("/api/docs", include_in_schema=False)
async def api_docs_page() -> HTMLResponse:
    # The page holds no value of the product, thus it is the same file that `los serve-api` gives.
    return HTMLResponse(SWAGGER_PAGE.read_text(encoding="utf-8"))

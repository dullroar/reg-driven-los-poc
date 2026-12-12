"""Specification pages: the text, the traceability table, one ID with its code and tests, the decisions, the API."""

from __future__ import annotations

import re

from fastapi import APIRouter, Request

from los.web.deps import UserDep, helpers_for, official_citation_parts, operate, render
from los.web.markdown import to_html
from los.web.routes.compliance import _data

router = APIRouter()
# Each role but the appraiser: the registry does not let the appraiser read the specification.
NAV = [
    (
        "Specification",
        "/spec",
        (
            "loan_officer",
            "customer_service_rep",
            "underwriter",
            "compliance",
            "examiner",
            "approver",
            "closer",
            "funding_authorizer",
            "funding_releaser",
            "administrator",
        ),
        "The specification, the traceability table, the decisions and the API.",
    )
]

_HEADING_TAG = re.compile(r"<h([1-6])>")


def _spec_html(request: Request, markdown: str) -> str:
    with helpers_for(request):
        return to_html(markdown, resolve=official_citation_parts)


def _with_anchors(html: str, headings: list[dict]) -> str:
    """Put the anchor of each heading on its tag, in order. The renderer makes one tag for each heading."""
    anchors = iter(item["anchor"] for item in headings)

    def put(found: re.Match) -> str:
        anchor = next(anchors, None)
        return f'<h{found.group(1)} id="{anchor}">' if anchor else found.group(0)

    return _HEADING_TAG.sub(put, html)


@router.get("/spec")
async def spec_page(request: Request, _user: UserDep):
    data = _data(operate(request, "spec.document"))
    return render(
        request,
        "spec/document.html",
        html=_with_anchors(_spec_html(request, data["markdown"]), data["headings"]),
        headings=data["headings"],
    )


@router.get("/trace")
async def trace_page(request: Request, _user: UserDep):
    data = _data(operate(request, "spec.trace"))
    return render(request, "spec/trace.html", items=data["items"])


@router.get("/trace/{spec_id}")
async def trace_item_page(request: Request, spec_id: str, _user: UserDep):
    data = _data(operate(request, "spec.trace_item", path={"spec_id": spec_id}))
    return render(request, "spec/trace_item.html", d=data, text_html=_spec_html(request, data["text"]))


@router.get("/decisions")
async def decisions_page(request: Request, _user: UserDep):
    data = _data(operate(request, "spec.decisions"))
    return render(request, "spec/decisions.html", notice=data["notice"], items=data["items"])


@router.get("/operations")
async def operations_page(request: Request, _user: UserDep):
    data = _data(operate(request, "system.operations"))
    return render(request, "spec/operations.html", items=data["items"])

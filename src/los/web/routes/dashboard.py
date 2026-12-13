"""The compliance dashboard: one row for each application and one mark for each regime (decision D-5).

The page only reads. `regimes.dashboard` gives the marks and `regimes.status` gives the reasons of one application.
The operations decide who may read.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from los.operations import Outcome
from los.web.deps import UserDep, error_context, operate, render
from los.web.reason_context import enrich_reasons
from los.web.routes.compliance_file import _plain

router = APIRouter()
PAGE = "/compliance/dashboard"
# Each role that may call `regimes.dashboard`: each staff role and the examiner. Not the appraiser.
ROLES = [
    "loan_officer",
    "customer_service_rep",
    "underwriter",
    "approver",
    "closer",
    "funding_authorizer",
    "funding_releaser",
    "compliance",
    "administrator",
    "examiner",
]
NAV = [("Compliance dashboard", PAGE, ROLES, "The compliance mark of each regime for each application.")]
PROBLEM_MARKS = ("out_of_compliance", "attention")
LEGEND = ("out_of_compliance", "attention", "in_compliance", "not_applicable")


def _data(outcome: Outcome) -> dict:
    """The data of one read operation. A refusal gives the error page with the same status."""
    if not outcome.ok:
        raise HTTPException(status_code=outcome.status, detail=error_context(outcome)["message"])
    return outcome.data


def _reasons(request: Request, row: dict) -> dict:
    """The red and yellow regimes of one application, each with its red and yellow reasons."""
    status = _data(operate(request, "regimes.status", path={"application_id": row["application_id"]}))
    regimes = [
        {**regime, "reasons": [item for item in regime["reasons"] if item["mark"] in PROBLEM_MARKS]}
        for regime in status["regimes"]
        if regime["regime_id"] in row["marks"] and regime["mark"] in PROBLEM_MARKS
    ]
    for regime in regimes:
        for reason in regime["reasons"]:
            reason["text"] = _plain(reason["text"])
    enrich_reasons(request, row["application_id"], regimes)
    return {**row, "regimes": regimes}


@router.get(PAGE)
async def dashboard_page(request: Request, _user: UserDep, show: str = "problems", regime: str | None = None):
    every = show == "all"
    query = {} if every else {"only": "problems"}
    if regime:
        query["regime"] = regime
    data = _data(operate(request, "regimes.dashboard", query=query))
    with_problem = [row for row in data["items"] if set(row["marks"].values()) & set(PROBLEM_MARKS)]
    return render(
        request,
        "dashboard/index.html",
        page=PAGE,
        every=every,
        selected_regime=regime,
        legend=LEGEND,
        problem_marks=PROBLEM_MARKS,
        regimes=data["regimes"],
        items=data["items"],
        details=[_reasons(request, row) for row in with_problem],
    )

"""The start page: a person chooses a job role. It needs no sign-in. Each button posts to `/sign-in`."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from los.web.deps import SessionDep, operate, render
from los.web.routes.help import OTHER_AID, ROLE_AIDS, job_aids, signed_in_user

router = APIRouter()
# One sentence on the work of each role. The six job roles have a tile, in the order of `ROLE_AIDS`.
WORK = {
    "loan_officer": "Take applications, price the credit and move each application to its final action.",
    "customer_service_rep": "Enter the data, make the documents and call about missing items.",
    "underwriter": "Analyse the credit and write the credit narrative.",
    "appraiser": "Value the property that secures a loan.",
    "compliance": "Monitor how each application obeys the regulations.",
    "examiner": "Read the records and audit the work. You change no data.",
    "approver": "Approve decisions within your delegated authority.",
    "closer": "Close and book loans.",
    "funding_authorizer": "Authorize disbursements.",
    "funding_releaser": "Release the money of authorized disbursements.",
    "administrator": "Manage users, parameters and the demonstration clock.",
}


def _tile(role: str, labels: dict[str, str], users: list[dict], aids: dict) -> dict:
    aid = ROLE_AIDS.get(role, OTHER_AID)
    return {
        "address": role.replace("_", "-"),
        "label": labels[role],
        "work": WORK.get(role, ""),
        "users": [user for user in users if role in user["roles"]],
        # With no job aid in the folder, the link goes to the list, which says so.
        "aid": f"/help/{aid}" if aid in aids else "/help",
    }


def _read(request: Request) -> tuple[dict[str, str], list[dict]]:
    """The label of each role and the demonstration users."""
    signed_in_user(request)
    roles = operate(request, "system.roles")
    users = operate(request, "users.list")
    labels = {item["role"]: item["label"] for item in roles.data["items"]}
    return labels, users.data["items"]


@router.get("/start")
async def start_page(request: Request, _session: SessionDep):
    labels, users = _read(request)
    aids = job_aids(request)
    others = [user for user in users if not set(user["roles"]) & set(ROLE_AIDS)]
    return render(
        request, "start/index.html", tiles=[_tile(role, labels, users, aids) for role in ROLE_AIDS], others=others
    )


@router.get("/start/{address}")
async def start_role_page(request: Request, address: str, _session: SessionDep):
    labels, users = _read(request)
    role = next((role for role in labels if role.replace("_", "-") == address), None)
    if role is None:
        raise HTTPException(status_code=404, detail="There is no such role. Open the start page and choose a role.")
    return render(request, "start/role.html", tiles=[_tile(role, labels, users, job_aids(request))])

"""The help pages: the job aids as pages. They need no sign-in, because the start page links to them.

A job aid is a file `Job Aid-<Role>.md` in the folder `app.state.docs_dir`. Its address is `/help/<name>`, where
the name is `<Role>` in small letters with `-` for each space. A page serves only a file that the folder holds.
"""

from __future__ import annotations

import re
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse

from los.web.deps import COOKIE, SessionDep, operate, redirect, render, unsign
from los.web.markdown import to_html

router = APIRouter()
# The header of each page gets this link. It opens the job aid of the role of the user.
NAV = [("Help", "/help/mine", [], "The job aid of your role.", 900)]
PREFIX = "Job Aid-"
# The name of the job aid of each job role. Each other role has the shared job aid.
ROLE_AIDS = {
    "loan_officer": "loan-officer",
    "customer_service_rep": "customer-service-rep",
    "underwriter": "credit-analyst",
    "appraiser": "appraiser",
    "compliance": "compliance-specialist",
    "examiner": "examiner",
}
OTHER_AID = "other-roles"
IMAGE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}


def _inside(path: Path, folder: Path) -> bool:
    """True when `path` is a file that stays in `folder` after each `..` and each link."""
    try:
        return path.resolve().is_relative_to(folder.resolve()) and path.is_file()
    except (OSError, ValueError):  # a name that the system does not accept
        return False


def job_aids(request: Request) -> dict[str, tuple[str, Path]]:
    """Each job aid of the folder as `{name: (title, path)}`: the six job roles first, in their order."""
    folder: Path = request.app.state.docs_dir
    found = {}
    for path in sorted(folder.glob(f"{PREFIX}*.md")):
        if _inside(path, folder):
            title = path.stem.removeprefix(PREFIX)
            found[title.lower().replace(" ", "-")] = (title, path)
    order = [*ROLE_AIDS.values(), OTHER_AID]
    return dict(sorted(found.items(), key=lambda item: order.index(item[0]) if item[0] in order else len(order)))


def signed_in_user(request: Request) -> dict | None:
    """The signed-in user of a page that needs no sign-in, or `None`."""
    user_id = unsign(request.cookies.get(COOKIE))
    if not user_id:
        return None
    outcome = operate(request, "users.get", path={"user_id": user_id})
    if not outcome.ok:
        return None
    request.state.user = outcome.data
    return outcome.data


def _own_aid(user: dict | None, aids: dict) -> str | None:
    """The name of the job aid of the user, when the folder holds it. A job role comes before each other role."""
    if user is None:
        return None
    name = next((ROLE_AIDS[role] for role in ROLE_AIDS if role in user["roles"]), OTHER_AID)
    return name if name in aids else None


@router.get("/help")
async def help_list(request: Request, _session: SessionDep):
    aids = job_aids(request)
    own = _own_aid(signed_in_user(request), aids)
    items = [{"name": name, "title": title} for name, (title, _path) in aids.items()]
    return render(request, "help/list.html", items=items, own=own)


@router.get("/help/mine")
async def help_mine(request: Request, _session: SessionDep):
    own = _own_aid(signed_in_user(request), job_aids(request))
    return redirect(f"/help/{own}" if own else "/help")


@router.get("/help/images/{image:path}")
async def help_image(request: Request, image: str):
    folder: Path = request.app.state.docs_dir / "images"
    path = folder / image
    media_type = IMAGE_TYPES.get(path.suffix.lower())
    if media_type is None or not _inside(path, folder):
        raise HTTPException(status_code=404, detail="There is no such image.")
    return FileResponse(path, media_type=media_type)


@router.get("/help/glossary")
async def help_glossary(request: Request, _session: SessionDep):
    # The glossary is next to the folder of the job aids. The job aids link to it as `../glossary.md`.
    path: Path = request.app.state.docs_dir.parent / "glossary.md"
    if not path.is_file():
        raise HTTPException(status_code=404, detail="There is no glossary.")
    signed_in_user(request)
    text = re.sub(r"<!--.*?-->", "", path.read_text(encoding="utf-8"), flags=re.S)
    return render(request, "help/show.html", title="Glossary", html=to_html(text))


@router.get("/help/{name}")
async def help_page(request: Request, name: str, _session: SessionDep):
    # The name only selects a job aid of the list. It is never a part of a path.
    found = job_aids(request).get(name)
    if found is None:
        raise HTTPException(status_code=404, detail="There is no such job aid.")
    signed_in_user(request)
    title, path = found
    html = to_html(path.read_text(encoding="utf-8")).replace('href="../glossary.md', 'href="/help/glossary')
    return render(request, "help/show.html", title=title, html=html)

"""Feedback from a tester about a page. It changes no data of a loan: it writes only the table `feedback`."""

from __future__ import annotations

import json
from urllib.parse import urlsplit

from los.clock import SystemClock
from los.db.connection import transaction
from los.errors import FactError
from los.runtime import Runtime

KINDS = ("problem", "not clear", "idea")
TEXTS = ("did", "expected", "happened")
MAX_TEXT = 4000
MAX_PAGE = 2000


def _application_of_page(rt: Runtime, page: str) -> str | None:
    """The first part of the path of the page that is the ID of an application."""
    sql = "SELECT 1 FROM application WHERE id = ?"
    parts = urlsplit(page).path.split("/")
    return next((part for part in parts if part and rt.conn.execute(sql, (part,)).fetchone()), None)


def record_feedback(rt: Runtime, user_id: str, roles: list[str], kind: str, page: str, texts: dict[str, str]) -> int:
    """Store one feedback and return its number. Raise `FactError` for a value that is not valid."""
    if kind not in KINDS:
        raise FactError("Select a kind of feedback.", field="kind")
    if not page.startswith("/") or page.startswith("//") or len(page) > MAX_PAGE:
        raise FactError("The address of the page must start with one `/`.", field="page")
    clean = {name: texts.get(name, "").strip() for name in TEXTS}
    for name, text in clean.items():
        if len(text) > MAX_TEXT:
            raise FactError(f"Write not more than {MAX_TEXT} characters in each text.", field=name)
    if not any(clean.values()):
        raise FactError("Write one text or more.", field="did")
    row = (
        SystemClock().now().isoformat(),  # the time of the computer, also when the demonstration clock is set
        rt.clock.now().isoformat(),
        user_id,
        json.dumps(roles),
        page,
        _application_of_page(rt, page),
        kind,
        *(clean[name] for name in TEXTS),
    )
    with transaction(rt.conn):
        cursor = rt.conn.execute(
            "INSERT INTO feedback (recorded_at, demo_at, user_id, roles, page, application_id, kind, did, expected,"
            " happened) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            row,
        )
    return int(cursor.lastrowid)

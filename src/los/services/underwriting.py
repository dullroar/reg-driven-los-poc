"""Underwriting records before the decision: the standard results and the exceptions to them.

Specification Part II section 3.11 and section 10 (CD-1). The code computes no standard and names none: the
standards and their thresholds are institution policy. The underwriter records the result of each standard.
An exception has no approver when it is recorded. The user who records the decision approves it (CD-1).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from los.db.connection import transaction
from los.errors import FactError
from los.runtime import Runtime
from los.spec import implements
from los.types import new_id

RESULT = "underwriting_standard_result"
EXCEPTION = "underwriting_exception"
SOURCE = "staff_observed"


def _check_application(rt: Runtime, application_id: str) -> None:
    if rt.conn.execute("SELECT 1 FROM application WHERE id = ?", (application_id,)).fetchone() is None:
        raise FactError(f"The application '{application_id}' does not exist.")


def _insert_key(rt: Runtime, table: str, row_id: str, application_id: str, by: str) -> None:
    rt.conn.execute(
        f"INSERT INTO {table} (id, application_id, created_at, created_by) VALUES (?, ?, ?, ?)",
        (row_id, application_id, rt.clock.now().isoformat(), by),
    )


def _result_id(application_id: str, standard: str) -> str:
    return f"{application_id}:{standard}"


def _text(value: Any) -> str:
    return "" if value is None else str(value)


@implements("CD-1", "039")
def record_standards(rt: Runtime, application_id: str, standards: Iterable[Mapping[str, Any]], *, by: str) -> None:
    """Record the result of each standard. A second result for one standard is a new value; the history stays."""
    _check_application(rt, application_id)
    if not by:
        raise FactError("Say who records the standards (by).")
    items = [dict(item) for item in standards]
    for item in items:
        name = item.get("standard")
        if not isinstance(name, str) or not name.strip():
            raise FactError("A standard result needs a 'standard' name.")
        if not isinstance(item.get("met"), bool):
            raise FactError(f"The standard '{name}' needs 'met' as true or false.")
    with transaction(rt.conn):
        for item in items:
            name = item["standard"].strip()
            result_id = _result_id(application_id, name)
            known = rt.conn.execute(f"SELECT 1 FROM {RESULT} WHERE id = ?", (result_id,)).fetchone()
            if known is None:
                _insert_key(rt, RESULT, result_id, application_id, by)
            values = {
                "standard": name,
                "measured": _text(item.get("measured")),
                "threshold": _text(item.get("threshold")),
                "met": item["met"],
            }
            for attribute, value in values.items():
                rt.store.set(
                    RESULT,
                    result_id,
                    attribute,
                    value,
                    source=SOURCE,
                    collected_by=by,
                    change_reason="standard result recorded again",
                )


def _standards(rt: Runtime, application_id: str) -> list[dict[str, Any]]:
    rows = rt.conn.execute(f"SELECT id FROM {RESULT} WHERE application_id = ? ORDER BY rowid", (application_id,))
    found: list[dict[str, Any]] = []
    for row in rows.fetchall():
        facts = rt.store.current(RESULT, row["id"])
        if "standard" in facts and "met" in facts:
            found.append(
                {
                    "standard": facts["standard"].value,
                    "measured": facts["measured"].value if "measured" in facts else "",
                    "threshold": facts["threshold"].value if "threshold" in facts else "",
                    "met": facts["met"].value,
                }
            )
    return found


def _exceptions(rt: Runtime, application_id: str) -> list[dict[str, Any]]:
    rows = rt.conn.execute(f"SELECT id FROM {EXCEPTION} WHERE application_id = ? ORDER BY rowid", (application_id,))
    found: list[dict[str, Any]] = []
    for row in rows.fetchall():
        facts = rt.store.current(EXCEPTION, row["id"])
        if "standard" in facts and "compensating_factors" in facts:
            found.append(
                {
                    "standard": facts["standard"].value,
                    "compensating_factors": facts["compensating_factors"].value,
                }
            )
    return found


def get(rt: Runtime, application_id: str) -> dict[str, Any]:
    """The current standard results and the exceptions on file: `{"standards": [...], "exceptions": [...]}`."""
    return {"standards": _standards(rt, application_id), "exceptions": _exceptions(rt, application_id)}


@implements("CD-1", "046")
def add_exception(rt: Runtime, application_id: str, *, standard: str, compensating_factors: str, by: str) -> str:
    """Record an exception to one standard that is not met. Return the exception ID.

    Raise `FactError` for a standard with no result on file, a standard that is met, or no compensating factors.
    """
    _check_application(rt, application_id)
    if not by:
        raise FactError("Say who records the exception (by).")
    if not isinstance(compensating_factors, str) or not compensating_factors.strip():
        raise FactError("An exception needs compensating factors.", spec_ids=("CD-1",))
    result = next((s for s in _standards(rt, application_id) if s["standard"] == standard), None)
    if result is None:
        raise FactError(f"The standard '{standard}' has no result on file.", spec_ids=("CD-1",))
    if result["met"]:
        raise FactError(f"The standard '{standard}' is met. It needs no exception.", spec_ids=("CD-1",))
    exception_id = new_id()
    with transaction(rt.conn):
        _insert_key(rt, EXCEPTION, exception_id, application_id, by)
        rt.store.set(EXCEPTION, exception_id, "standard", standard, source=SOURCE, collected_by=by)
        rt.store.set(
            EXCEPTION,
            exception_id,
            "compensating_factors",
            compensating_factors.strip(),
            source=SOURCE,
            collected_by=by,
        )
    return exception_id

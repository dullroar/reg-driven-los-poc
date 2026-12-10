"""The term sets of a credit request at three stages: approved, executed and booked.

A term set is the amount, the rate, the dates, the accrual basis and the payment of a credit request at one
stage. A row is never changed. A new record for a stage is a new row; the newest row of a stage counts.
`reconcile` compares two stages field by field. The comparison is exact: one basis point of rate is a
difference. A later step uses it for the three-way reconciliation.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any

from los.db.connection import transaction
from los.errors import FactError, WorkflowError
from los.runtime import Runtime
from los.types import money, rate

STAGES = ("approved", "executed", "booked")
FIELDS = (
    "amount",
    "rate",
    "maturity_date",
    "first_payment_date",
    "accrual_basis",
    "payment_frequency",
    "payment_amount",
)


@dataclass(frozen=True)
class Difference:
    """One field that differs between two stages."""

    field: str
    value_a: Any
    value_b: Any


def _text(field: str, value: Any) -> str:
    """The stored text of one field. Raise `FactError` for a value that the type refuses."""
    if field in ("amount", "payment_amount"):
        return format(money(value), "f")
    if field == "rate":
        return format(rate(value), "f")
    if field in ("maturity_date", "first_payment_date"):
        if isinstance(value, str):
            try:
                value = date.fromisoformat(value)
            except ValueError:
                raise FactError(f"{field}: '{value}' is not a date") from None
        if not isinstance(value, date):
            raise FactError(f"{field}: expected a date")
        return value.isoformat()
    if not isinstance(value, str) or not value:
        raise FactError(f"{field}: expected text")
    return value


def record_terms(rt: Runtime, credit_request_id: str, stage: str, terms: dict[str, Any], *, by: str) -> int:
    """Append one term set. Return its ID. `terms` has all seven fields of `FIELDS`."""
    if stage not in STAGES:
        raise WorkflowError(f"The stage '{stage}' is not one of: {', '.join(STAGES)}.")
    if not by:
        raise FactError("Say who recorded the terms (by).")
    missing = [f for f in FIELDS if terms.get(f) in (None, "")]
    if missing:
        raise FactError(f"The terms miss: {', '.join(missing)}.")
    unknown = sorted(set(terms) - set(FIELDS))
    if unknown:
        raise FactError(f"The terms have unknown fields: {', '.join(unknown)}.")
    if rt.conn.execute("SELECT 1 FROM credit_request WHERE id = ?", (credit_request_id,)).fetchone() is None:
        raise FactError(f"The credit request '{credit_request_id}' does not exist.")
    values = [_text(f, terms[f]) for f in FIELDS]
    with transaction(rt.conn):
        cursor = rt.conn.execute(
            "INSERT INTO term_set (credit_request_id, stage, amount, rate, maturity_date, first_payment_date,"
            " accrual_basis, payment_frequency, payment_amount, recorded_by, recorded_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (credit_request_id, stage, *values, by, rt.clock.now().isoformat()),
        )
        term_id = int(cursor.lastrowid)  # type: ignore[arg-type]
        if stage == "executed":
            basis = rt.store.get("credit_request", credit_request_id, "respa_transaction_basis")
            if (
                basis is not None
                and isinstance(basis.value, dict)
                and isinstance(basis.value.get("assistance_3h"), dict)
            ):
                from los.rules.engine import run_rules

                row = rt.conn.execute(
                    "SELECT application_id FROM credit_request WHERE id=?", (credit_request_id,)
                ).fetchone()
                if row:
                    run_rules(rt, row[0], by=by)
    return term_id


def current_terms(rt: Runtime, credit_request_id: str, stage: str) -> dict[str, Any] | None:
    """The newest term set of a stage, with `Decimal` and `date` values, or `None`."""
    row = rt.conn.execute(
        "SELECT * FROM term_set WHERE credit_request_id = ? AND stage = ? ORDER BY term_set_id DESC LIMIT 1",
        (credit_request_id, stage),
    ).fetchone()
    if row is None:
        return None
    result: dict[str, Any] = {}
    for name in FIELDS:
        if name in ("amount", "payment_amount", "rate"):
            result[name] = Decimal(row[name])
        elif name in ("maturity_date", "first_payment_date"):
            result[name] = date.fromisoformat(row[name])
        else:
            result[name] = row[name]
    return result


def reconcile(rt: Runtime, credit_request_id: str, stage_a: str, stage_b: str) -> list[Difference]:
    """Compare the newest term sets of two stages. Return the fields that differ. The comparison is exact."""
    found: list[dict[str, Any]] = []
    for stage in (stage_a, stage_b):
        if stage not in STAGES:
            raise WorkflowError(f"The stage '{stage}' is not one of: {', '.join(STAGES)}.")
        terms = current_terms(rt, credit_request_id, stage)
        if terms is None:
            raise WorkflowError(f"No terms are recorded for the credit request '{credit_request_id}' at '{stage}'.")
        found.append(terms)
    first, second = found
    return [Difference(name, first[name], second[name]) for name in FIELDS if first[name] != second[name]]

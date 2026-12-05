"""The interface batch control (control IC-5).

A batch has a name, a record count and a control total. The sender writes both when it builds the batch. The
receiver compares both with what it got. A difference sets the status `held`, and nothing moves on.

The example interface is the export of booked loans to a core system, as CSV text.
"""

from __future__ import annotations

import csv
import io
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any

from los.db.connection import transaction
from los.errors import ControlError, FactError
from los.reports.ybs import snapshot_amount
from los.runtime import Runtime
from los.spec import implements

CORE_EXPORT_NAME = "core_booked_loans"
CORE_EXPORT_FIELDS = ("loan_id", "credit_request_id", "amount", "rate", "booked_at")


@dataclass(frozen=True)
class Batch:
    batch_id: int
    name: str
    record_count: int
    control_total: Decimal
    status: str


def _total(records: Sequence[Mapping[str, Any]], amount_field: str) -> Decimal:
    total = Decimal(0)
    for index, record in enumerate(records, start=1):
        try:
            amount = Decimal(str(record[amount_field]))
            if not amount.is_finite():
                raise InvalidOperation
            total += amount
        except (KeyError, TypeError, InvalidOperation):
            raise FactError(f"Record {index} has no valid amount in '{amount_field}'.") from None
    return total


def get_batch(rt: Runtime, batch_id: int) -> Batch:
    row = rt.conn.execute("SELECT * FROM interface_batch WHERE batch_id = ?", (batch_id,)).fetchone()
    if row is None:
        raise FactError(f"The batch {batch_id} does not exist.")
    return Batch(row["batch_id"], row["name"], row["record_count"], Decimal(row["control_total"]), row["status"])


@implements("IC-5", "213")
def build_batch(rt: Runtime, name: str, records: Sequence[Mapping[str, Any]], amount_field: str) -> Batch:
    """Write the count and the control total (the sum of `amount_field`) of the records. Status `built`."""
    total = _total(records, amount_field)
    with transaction(rt.conn):
        cursor = rt.conn.execute(
            "INSERT INTO interface_batch (name, record_count, control_total, status, built_at) VALUES (?,?,?,?,?)",
            (name, len(records), format(total, "f"), "built", rt.clock.now().isoformat()),
        )
    return get_batch(rt, int(cursor.lastrowid))  # type: ignore[arg-type]


@implements("IC-5")
def mark_sent(rt: Runtime, batch_id: int) -> Batch:
    """The sender sent a built batch."""
    batch = get_batch(rt, batch_id)
    if batch.status != "built":
        raise ControlError(f"The batch {batch_id} is '{batch.status}'. Only a built batch is sent.", spec_ids=("IC-5",))
    with transaction(rt.conn):
        rt.conn.execute("UPDATE interface_batch SET status = 'sent' WHERE batch_id = ?", (batch_id,))
    return get_batch(rt, batch_id)


@implements("IC-5", "213")
def receive_batch(
    rt: Runtime, batch_id: int, records: Sequence[Mapping[str, Any]], amount_field: str = "amount"
) -> Batch:
    """Compare the count and the total of the received records with the batch. A match sets `accepted`.

    A difference sets `held`. A batch that is `accepted` or `held` already is refused.
    """
    batch = get_batch(rt, batch_id)
    if batch.status not in ("built", "sent"):
        raise ControlError(f"The batch {batch_id} is '{batch.status}' already.", spec_ids=("IC-5",))
    try:
        total = _total(records, amount_field)
        ok = len(records) == batch.record_count and total == batch.control_total
    except FactError:
        ok = False
    with transaction(rt.conn):
        rt.conn.execute(
            "UPDATE interface_batch SET status = ? WHERE batch_id = ?", ("accepted" if ok else "held", batch_id)
        )
    return get_batch(rt, batch_id)


def booked_loan_records(rt: Runtime) -> list[dict[str, Any]]:
    """One record for each loan that has an origination snapshot, from the snapshot (not recomputed)."""
    records: list[dict[str, Any]] = []
    rows = rt.conn.execute(
        "SELECT s.loan_id, s.written_at, s.content, l.credit_request_id FROM origination_snapshot s"
        " JOIN loan l ON l.id = s.loan_id ORDER BY s.loan_id"
    ).fetchall()
    for row in rows:
        content = json.loads(row["content"])
        amount = snapshot_amount(content)
        booked = content.get("term_sets", {}).get("booked", {})
        records.append(
            {
                "loan_id": row["loan_id"],
                "credit_request_id": row["credit_request_id"],
                "amount": format(amount, "f") if amount is not None else "",
                "rate": booked.get("rate", "") if isinstance(booked, dict) else "",
                "booked_at": row["written_at"],
            }
        )
    return records


def to_csv(records: Sequence[Mapping[str, Any]], fields: Sequence[str] = CORE_EXPORT_FIELDS) -> str:
    """CSV text with a header line."""
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=list(fields), lineterminator="\n")
    writer.writeheader()
    writer.writerows(records)
    return out.getvalue()


def from_csv(text: str) -> list[dict[str, str]]:
    """The records of CSV text."""
    return list(csv.DictReader(io.StringIO(text)))


@implements("IC-5")
def export_booked_loans(rt: Runtime) -> tuple[Batch, str]:
    """The core-system export: build the batch for the booked loans and return it with the CSV text."""
    records = booked_loan_records(rt)
    return build_batch(rt, CORE_EXPORT_NAME, records, "amount"), to_csv(records)

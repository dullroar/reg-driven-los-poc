"""The YBS report (requirements 095 to 104; rule AR-14).

The report counts the booked loans of a period by the three flags: young, beginning and small. It reads the flags
that the origination snapshot froze at booking. It never recomputes them (requirement 103). A later change of a
fact does not change the report.

The shape of the snapshot content that this report reads is in the issue `c14-reports-snapshot-shape.md`.
"""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal
from typing import Any

from los.runtime import Runtime
from los.spec import implements

FLAGS = ("young", "beginning", "small")


def _ar14_items(content: dict[str, Any]) -> list[dict[str, Any]]:
    """The AR-14 determinations of the credit request of the loan. A snapshot can hold those of other requests."""
    found = content.get("determinations", [])
    items = found.values() if isinstance(found, dict) else found if isinstance(found, list) else []
    own = content.get("credit_request_id")
    return [
        item
        for item in items
        if isinstance(item, dict) and item.get("rule_id") == "AR-14" and item.get("subject_id", own) == own
    ]


def snapshot_not_applicable(content: dict[str, Any]) -> bool:
    """Exclude a decided out-of-scope snapshot, without allowing an unresolved scope to be overridden."""
    return any(
        item.get("effective_outcome") == "not_applicable"
        and isinstance(item.get("details", {}), dict)
        and item.get("details", {}).get("scope_status") not in ("unresolved", "included")
        and ("scope_status" not in item.get("details", {}) or item.get("outcome") == "not_applicable")
        for item in _ar14_items(content)
    )


def snapshot_flags(content: dict[str, Any]) -> dict[str, bool] | None:
    """The three YBS flags of a snapshot (the AR-14 determination in it), or `None` when it has none."""
    for item in _ar14_items(content):
        details = item.get("details", {})
        if not isinstance(details, dict):
            continue
        if "scope_status" in details and (
            details["scope_status"] != "included" or item.get("outcome") not in ("ybs", "not_ybs")
        ):
            continue
        if item.get("effective_outcome") not in (None, "ybs", "not_ybs"):
            continue
        if details.get("scope_status") in ("unresolved", "excluded"):
            continue
        if all(type(details.get(flag)) is bool for flag in FLAGS):
            return {flag: details[flag] for flag in FLAGS}
    return None


def snapshot_amount(content: dict[str, Any]) -> Decimal | None:
    """The booked amount of a snapshot, or `None` when it has none."""
    booked = content.get("term_sets", {}).get("booked", {})
    amount = booked.get("amount") if isinstance(booked, dict) else None
    return None if amount in (None, "") else Decimal(str(amount))


@implements("103", "104")
def ybs_report(rt: Runtime, period_start: date, period_end: date) -> dict[str, Any]:
    """Counts and amounts of the loans booked from `period_start` to `period_end` (both days count).

    The result has `loans` and `amount` for all loans, a `{count, amount}` entry for each flag, `any_flag`,
    `no_flag`, and `unflagged`: the IDs of the snapshots that hold no flags or no amount. A loan with AR-14
    `not_applicable` is not agricultural credit: the report does not count it and does not list it.
    """
    zero = lambda: {"count": 0, "amount": Decimal(0)}  # noqa: E731
    report: dict[str, Any] = {
        "period_start": period_start.isoformat(),
        "period_end": period_end.isoformat(),
        "loans": 0,
        "amount": Decimal(0),
        **{flag: zero() for flag in FLAGS},
        "any_flag": zero(),
        "no_flag": zero(),
        "unflagged": [],
    }
    rows = rt.conn.execute("SELECT loan_id, written_at, content FROM origination_snapshot ORDER BY loan_id").fetchall()
    for row in rows:
        written = date.fromisoformat(row["written_at"][:10])
        if not period_start <= written <= period_end:
            continue
        content = json.loads(row["content"])
        if snapshot_not_applicable(content):
            continue
        flags = snapshot_flags(content)
        amount = snapshot_amount(content)
        if flags is None or amount is None:
            report["unflagged"].append(row["loan_id"])
            continue
        report["loans"] += 1
        report["amount"] += amount
        for flag in FLAGS:
            if flags[flag]:
                report[flag]["count"] += 1
                report[flag]["amount"] += amount
        bucket = report["any_flag"] if any(flags.values()) else report["no_flag"]
        bucket["count"] += 1
        bucket["amount"] += amount
    return report

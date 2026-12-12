"""Original booked principal by the request's activity as recorded at booking (041)."""

import json
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.spec import implements


def supported_activity(facts, booking_date, codes):
    """Return a supported activity code or None when evidence is absent or not yet effective."""
    if not isinstance(facts, dict):
        return None
    code = facts.get("business_activity_class")
    basis = facts.get("classification_basis")
    entry = basis.get("business_activity_class") if isinstance(basis, dict) else None
    if code not in codes or not isinstance(entry, dict) or entry.get("code") != code:
        return None
    source = entry.get("source")
    if not isinstance(source, str) or not source.strip():
        return None
    try:
        effective = date.fromisoformat(entry.get("effective_date", ""))
    except (ValueError, TypeError):
        return None
    return code if effective <= booking_date else None


@implements("041")
def classification_report(rt):
    """Sum known original booked principal by activity; unknown principal prevents reconciliation."""
    codes = [item.code for item in rt.catalog.codes("credit_request.business_activity_class")]
    sums = {code: Decimal(0) for code in codes}
    unclassified = Decimal(0)
    missing = []
    rows = rt.conn.execute(
        "SELECT s.loan_id, s.written_at, s.content, l.credit_request_id FROM origination_snapshot s "
        "JOIN loan l ON l.id = s.loan_id ORDER BY s.loan_id"
    ).fetchall()
    for row in rows:
        try:
            content = json.loads(row["content"])
            if not isinstance(content, dict) or content.get("credit_request_id") != row["credit_request_id"]:
                raise ValueError
            booked = content["term_sets"]["booked"]
            raw = booked["amount"]
            amount = Decimal(str(raw))
            if not amount.is_finite() or amount < 0 or amount.as_tuple().exponent < -2:
                raise ValueError
            written = datetime.fromisoformat(row["written_at"])
            if written.tzinfo is None or written.utcoffset() is None:
                raise ValueError
            booking_date = written.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
        except (TypeError, KeyError, ValueError, InvalidOperation):
            missing.append(row["loan_id"])
            continue
        requests = content.get("credit_requests")
        matching = [
            item
            for item in (requests if isinstance(requests, list) else [])
            if isinstance(item, dict) and item.get("id") == row["credit_request_id"]
        ]
        activity = supported_activity(matching[0].get("facts"), booking_date, codes) if len(matching) == 1 else None
        if activity is None:
            unclassified += amount
        else:
            sums[activity] += amount
    fmt = lambda value: format(value, ".2f")  # noqa: E731
    total = unclassified + sum(sums.values(), Decimal(0))
    return {
        "classes": {key: fmt(value) for key, value in sums.items()},
        "unclassified": fmt(unclassified),
        "total": fmt(total),
        "missing_principal": missing,
        "reconciled": not missing,
    }

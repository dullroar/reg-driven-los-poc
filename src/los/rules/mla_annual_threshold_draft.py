"""Closed-end annual threshold oracle; no raw AR-03 behavior or document verification.

2026: §1026.3(b) comment 3(b)-3.xvii; 2027: 91 FR 76963, effective Jan 1.
The caller must authenticate the dated record and independently prove request scope.
"""

from datetime import date
from decimal import Decimal, InvalidOperation

THRESHOLDS = {2026: Decimal("73400"), 2027: Decimal("76300")}


def assess(evidence):
    if not isinstance(evidence, dict) or evidence.get("credit_form") != "closed_end":
        return "review"
    if any(
        evidence.get(k) is not False
        for k in (
            "secured_by_real_property",
            "secured_by_principal_dwelling",
            "private_education_loan",
            "section_1026_29",
        )
    ):
        return "review"
    if any(
        not isinstance(evidence.get(k), str) or not evidence[k].strip() for k in ("document_id", "source_reference")
    ):
        return "review"
    try:
        date_text = evidence["consummation_date"]
        when = date.fromisoformat(date_text)
        raw = evidence["credit_excluding_finance_charge"]
        if not isinstance(raw, str):
            return "review"
        amount = Decimal(raw)
    except (ValueError, TypeError, KeyError, InvalidOperation):
        return "review"
    threshold = THRESHOLDS.get(when.year)
    if when.isoformat() != date_text or threshold is None or not amount.is_finite() or amount < 0:
        return "review"
    return "z_exempt_3b" if amount > threshold else "review"

"""Run me when: I compare the synthetic disclosure clock across both products."""

import json
import os
import subprocess
from datetime import date
from pathlib import Path

from verify_rdd_join import _reviewer_identity

from los.calendars import BD_G, BD_P, CD, Calendars, add_days, is_business_day, nth_day_before, presumed_receipt

ROOT = Path(__file__).resolve().parents[1]
RULES = ["TRID-CD-3DAY", "TRID-LE-3DAY"]


def _review(cases):
    program = """
import json
import sys
from compliance_mcp.trid import evaluate_trid
for name, case in json.load(sys.stdin).items():
    decision = evaluate_trid(case)
    result = {rule["rule_id"]: {k: rule.get(k) for k in ("outcome", "value", "threshold")}
              for rule in decision["rule_results"] if rule["rule_id"] in json.loads(sys.argv[1])}
    print(json.dumps([name, result], sort_keys=True))
"""
    process = subprocess.run(
        [os.environ["RDD_REVIEW_PYTHON"], "-c", program, json.dumps(RULES)],
        cwd=os.environ["RDD_REVIEW_ROOT"],
        env={"PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1", "PYTHONUTF8": "1"},
        input=json.dumps(cases),
        capture_output=True,
        text=True,
        check=True,
        timeout=15,
    )
    return dict(json.loads(line) for line in process.stdout.splitlines())


def main():
    pin = _reviewer_identity()
    days = Calendars.from_reference(ROOT / "data/reference")
    observed, holiday = date(2026, 7, 3), date(2026, 7, 4)
    deposit, last_day, closes = date(2026, 6, 30), date(2026, 7, 2), date(2026, 7, 7)
    monday = date(2026, 7, 6)
    if days.holidays.get(holiday) != observed:
        raise ValueError("the observed holiday differs from the recorded source")
    if (
        is_business_day(observed, BD_G, days)
        or not is_business_day(observed, BD_P, days)
        or is_business_day(holiday, BD_P, days)
        or not is_business_day(holiday, CD, days)
        or add_days(deposit, 3, BD_G, days) != monday
        or nth_day_before(closes, 3, BD_P, days) != last_day
        or presumed_receipt(deposit, days) != observed
    ):
        raise ValueError("the local separate calendars disagree with the synthetic boundary")
    base = {
        "closed_end": True,
        "secured_by_real_property_or_cooperative_unit": True,
        "consumer_purpose": True,
        "consumer_natural_person": True,
        "application_received_date": deposit.isoformat(),
        "consummation_date": closes.isoformat(),
        "creditor_open_days": ["mon", "tue", "wed", "thu", "fri"],
        "creditor_closed_dates": [observed.isoformat()],
    }

    def delivery(day, method="in_person"):
        return {"delivery_date": day.isoformat(), "delivery_method": method}

    cases = {
        "on_time": {**base, "closing_disclosure": delivery(last_day)},
        "late": {**base, "closing_disclosure": delivery(observed)},
        "mailed": {**base, "closing_disclosure": delivery(deposit, "mail"), "consummation_date": "2026-07-08"},
        "missing_cd": base,
        "office_closed": {**base, "loan_estimate": delivery(monday)},
        "office_open": {**base, "loan_estimate": delivery(monday), "creditor_closed_dates": []},
    }
    actual = _review(cases)
    cd, le = RULES
    expected = (
        ("on_time", cd, "satisfied", last_day, last_day),
        ("late", cd, "not_satisfied", observed, last_day),
        ("mailed", cd, "satisfied", observed, observed),
        ("missing_cd", cd, "unable_to_determine", None, None),
        ("office_closed", le, "satisfied", monday, monday),
        ("office_open", le, "not_satisfied", monday, observed),
    )
    for label, rule, outcome, value, threshold in expected:
        if actual[label].get(rule) != {
            "outcome": outcome,
            "value": value.isoformat() if value else None,
            "threshold": threshold.isoformat() if threshold else None,
        }:
            raise ValueError(f"native clock evidence differs for {label}: {actual[label].get(rule)}")
        print(label, outcome)
    if _reviewer_identity() != pin:
        raise ValueError("the calendar witness reviewer changed during evaluation")


if __name__ == "__main__":
    main()

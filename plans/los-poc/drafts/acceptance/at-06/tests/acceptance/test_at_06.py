"""Acceptance test AT-06: an agricultural operating loan is outside Regulation Z and needs the FCA disclosure.

Specification Part II section 11, AT-06:

- Given: "Agricultural operating loan to an LLC"
- When: "AR-03 and AR-09 run"
- Then: "Reg Z exempt; EIR disclosure required; no Loan Estimate tasks exist; G-05 requires N-04"

The scenario is `data/seed/s02-ag-operating-llc`: the application `s02-app` and the credit request
`s02-cr-operating`. The seed loads facts only. The seed does not run the rules, so each test runs the rule engine
first (the When). Then the test reads the determinations, the deadline rows, the tasks and the gate G-05.
"""

from datetime import date
from decimal import Decimal

import pytest

import los.workflow.gates.g05_g07  # noqa: F401 - the import registers the gates G-05 to G-07
from los.deadlines.engine import deadlines_of
from los.rules import determinations
from los.rules.engine import run_rules
from los.services.disclosures import send_fca_disclosure
from los.services.facts import record_facts
from los.services.pricing import price
from los.workflow.gates import check
from los.workflow.tasks import tasks_of

pytestmark = pytest.mark.spec("AT-06")

APPLICATION = "s02-app"
CREDIT_REQUEST = "s02-cr-operating"
OFFICER = "u-officer"

# The deadline rows of the Loan Estimate and the Closing Disclosure (DL-01 to DL-07b).
LOAN_ESTIMATE_RULES = (
    "DL-01",
    "DL-02",
    "DL-03",
    "DL-04",
    "DL-04 receipt",
    "DL-05",
    "DL-06",
    "DL-07a",
    "DL-07b",
)
EIR_CONDITION = "DL-24"
EIR_BLOCKER = "DL-24_NOT_MET"


def _run_rules(rt) -> None:
    """Do the When: run AR-03, AR-09 and the other rules for the application."""
    run_rules(rt, APPLICATION, by=OFFICER)


def _outcome(rt, rule_id: str, subject_id: str) -> str | None:
    return determinations.effective_outcome(rt.conn, rule_id, subject_id)


def _g05_codes(rt) -> set[str]:
    return {blocker.code for blocker in check(rt, "G-05", APPLICATION).blockers}


def test_regulation_z_is_exempt(seeded_rt):
    """Then: Reg Z exempt. The purpose is agricultural, so AR-03 gives the exemption of 1026.3(a)(1)."""
    _run_rules(seeded_rt)

    assert _outcome(seeded_rt, "AR-01", CREDIT_REQUEST) == "agricultural"
    assert _outcome(seeded_rt, "AR-03", CREDIT_REQUEST) == "exempt_business_or_agricultural_purpose"


def test_eir_disclosure_is_required(seeded_rt):
    """Then: EIR disclosure required. AR-09 gives `required` because AR-03 is exempt."""
    _run_rules(seeded_rt)

    assert _outcome(seeded_rt, "AR-09", CREDIT_REQUEST) == "required"


def test_no_loan_estimate_tasks_exist(seeded_rt):
    """Then: no Loan Estimate tasks exist. No deadline row DL-01 to DL-07b and no task for them."""
    _run_rules(seeded_rt)

    rows = [row for row in deadlines_of(seeded_rt, APPLICATION) if row.deadline_rule_id in LOAN_ESTIMATE_RULES]
    assert rows == []
    tasks = [task for task in tasks_of(seeded_rt, APPLICATION, status=None) if task.spec_id in LOAN_ESTIMATE_RULES]
    assert tasks == []
    ar04 = _outcome(seeded_rt, "AR-04", CREDIT_REQUEST)
    assert ar04 != "covered"
    assert not determinations.is_blocking(ar04)


def test_g05_blocks_until_n04_is_sent(seeded_rt):
    """Then: G-05 requires N-04. Before N-04 is sent, the condition DL-24 is open and G-05 blocks."""
    _run_rules(seeded_rt)

    eir_rows = [row for row in deadlines_of(seeded_rt, APPLICATION) if row.deadline_rule_id == EIR_CONDITION]
    assert eir_rows
    assert all(row.status == "open" for row in eir_rows)
    result = check(seeded_rt, "G-05", APPLICATION)
    assert not result.passed
    assert EIR_BLOCKER in {blocker.code for blocker in result.blockers}
    assert any(blocker.spec_id == EIR_CONDITION for blocker in result.blockers)


def test_g05_has_no_dl24_blocker_after_n04_is_sent(seeded_rt):
    """Then: G-05 requires N-04. After N-04 is sent, DL-24 is met and G-05 has no DL-24 blocker."""
    _run_rules(seeded_rt)
    assert EIR_BLOCKER in _g05_codes(seeded_rt)

    # The scenario has no pricing terms and no prepayment terms. N-04 prints the rate, the EIR and the
    # prepayment terms, so the test records them through the services before the send.
    price(
        seeded_rt,
        CREDIT_REQUEST,
        {
            "note_rate": Decimal("7.250"),
            "rate_type": "fixed",
            "rate_set_date": date(2027, 3, 1),
            "accrual_basis": "actual_365",
        },
        by=OFFICER,
    )
    record_facts(
        seeded_rt,
        "credit_request",
        CREDIT_REQUEST,
        {"prepayment_penalty_months": 0, "prepayment_terms": "No prepayment penalty."},
        by=OFFICER,
        source="staff_observed",
    )
    ids = send_fca_disclosure(
        seeded_rt, APPLICATION, by=OFFICER, method="us_mail", credit_request_id=CREDIT_REQUEST
    )

    assert ids
    eir_rows = [row for row in deadlines_of(seeded_rt, APPLICATION) if row.deadline_rule_id == EIR_CONDITION]
    assert eir_rows
    assert all(row.status == "met" for row in eir_rows)
    assert EIR_BLOCKER not in _g05_codes(seeded_rt)

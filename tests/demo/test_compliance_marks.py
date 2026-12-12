"""The applications of the portfolio that show each compliance mark (finding F-02, decision D-5)."""

from pathlib import Path

import pytest

from los.cli import main
from los.demo import run_portfolio
from los.operations import call_operation, open_session

# The application, the regime and the mark that the portfolio shows.
MARKS = [
    ("11-late-loan-estimate", "reg_z_trid", "out_of_compliance"),
    ("12-late-action-notice", "ecoa", "out_of_compliance"),
    ("13-flood-no-insurance", "flood", "attention"),
    ("14-deadline-near", "reg_z_trid", "attention"),
    ("15-missing-fact", "ybs", "attention"),
    ("16-hpml", "hpml", "in_compliance"),
    ("17-over-lending-limit", "lending_limit", "attention"),
    ("18-override-waits", "fca_eligibility", "attention"),
]


@pytest.fixture(scope="module")
def portfolio(tmp_path_factory):
    """One database with the portfolio. The tests of this module only read it."""
    db = tmp_path_factory.mktemp("marks") / "los.sqlite3"
    assert main(["load", "--db", str(db)]) == 0
    saved = run_portfolio(db)
    return db, saved


def call(db: Path, name: str, user: str = "u-comp", **parts) -> dict:
    with open_session(db) as session:
        outcome = call_operation(session, user, name, **parts)
    assert outcome.ok, outcome.data
    return outcome.data


def status_of(portfolio, name: str, regime_id: str) -> dict:
    db, saved = portfolio
    found = call(db, "regimes.status", path={"application_id": saved[name]["app"]})
    (regime,) = [item for item in found["regimes"] if item["regime_id"] == regime_id]
    return regime


def of_application(portfolio, operation: str, name: str) -> dict:
    db, saved = portfolio
    return call(db, operation, path={"application_id": saved[name]["app"]})


def rules_of(regime: dict, mark: str) -> set[str]:
    return {reason["rule"] for reason in regime["reasons"] if reason["mark"] == mark}


@pytest.mark.parametrize(("name", "regime_id", "mark"), MARKS)
def test_the_application_shows_its_mark(portfolio, name, regime_id, mark):
    regime = status_of(portfolio, name, regime_id)
    assert regime["mark"] == mark, regime["reasons"]


def test_the_late_loan_estimate_is_the_missed_deadline(portfolio):
    assert "DL-01" in rules_of(status_of(portfolio, "11-late-loan-estimate", "reg_z_trid"), "out_of_compliance")


def test_the_denial_has_no_notice_after_the_deadline(portfolio):
    assert "DL-08" in rules_of(status_of(portfolio, "12-late-action-notice", "ecoa"), "out_of_compliance")
    assert of_application(portfolio, "decisions.get", "12-late-action-notice")["notice"]["sent"] is False


def test_the_flood_loan_cannot_close(portfolio):
    closing = of_application(portfolio, "closing.get", "13-flood-no-insurance")
    assert "DL-28_NOT_MET" in {item["code"] for item in closing["blockers"]}
    found = of_application(portfolio, "determinations.list", "13-flood-no-insurance")["items"]
    (item,) = [item for item in found if item["rule_id"] == "AR-16"]
    assert (item["effective_outcome"], item["override"]["approved"]) == ("designated_loan", False)


def test_atr_demo_booked_home_has_a_conclusion_and_portfolio_qm(portfolio):
    db, saved = portfolio
    loan = saved["08-booked-home"]
    assessment = call(db, "underwriting.preview_atr", user="u-uw1", path={"credit_request_id": loan["request"]})
    assert assessment["conclusion"] == "can_repay"
    assert assessment["details"]["qm_status"] == "qualified"
    assert assessment["details"]["presumption"] == "safe_harbor"
    assert assessment["details"]["dti"]["dti_percent"] == "29.80"


def test_the_near_deadline_is_due_in_two_days(portfolio):
    rows = of_application(portfolio, "deadlines.list", "14-deadline-near")["legal"]
    (row,) = [item for item in rows if item["deadline_rule_id"] == "DL-01"]
    assert (row["status"], row["due_at"]) == ("open", "2027-03-05")


def test_a_task_asks_for_the_missing_fact(portfolio):
    assert "AR-14" in rules_of(status_of(portfolio, "15-missing-fact", "ybs"), "attention")
    tasks = of_application(portfolio, "tasks.list", "15-missing-fact")["items"]
    assert any("AR-14" in str(task) for task in tasks)


def test_the_higher_priced_loan_has_the_appraisal_duties(portfolio):
    found = of_application(portfolio, "determinations.list", "16-hpml")["items"]
    (item,) = [item for item in found if item["rule_id"] == "AR-05"]
    db, _ = portfolio
    detail = call(db, "determinations.get", path={"determination_id": str(item["determination_id"])})
    assert item["outcome"] == "hpml"
    assert detail["details"]["appraisal_required"] is True


def test_the_group_is_over_the_lending_limit(portfolio):
    found = of_application(portfolio, "determinations.list", "17-over-lending-limit")["items"]
    (item,) = [item for item in found if item["rule_id"] == "AR-15"]
    assert (item["outcome"], item["effective_outcome"]) == ("over_limit", "over_limit")
    assert item["override"]["approved"] is False


def test_the_decision_gate_blocks_the_loan_over_the_limit(portfolio):
    """A refused decision writes nothing, so the shared database stays the same."""
    db, saved = portfolio
    values = saved["17-over-lending-limit"]
    terms = {
        "amount": "3000000.00",
        "rate": "7.000",
        "maturity_date": "2028-03-01",
        "first_payment_date": "2028-03-01",
        "accrual_basis": "actual_365",
        "payment_frequency": "at_maturity",
        "payment_amount": "3210000.00",
    }
    body = {"decision": "approve", "risk_rating": 4, "approved_terms": {values["request"]: terms}}
    with open_session(db) as session:
        outcome = call_operation(
            session, "u-appr1", "decisions.record", path={"application_id": values["app"]}, body=body
        )
    assert not outcome.ok
    assert "AR-15" in str(outcome.data), outcome.data


def test_the_override_waits_for_a_second_user(portfolio):
    found = of_application(portfolio, "determinations.list", "18-override-waits")["items"]
    (item,) = [item for item in found if item["rule_id"] == "AR-11"]
    assert item["override"]["approved"] is False
    assert item["override"]["requested_by"] == "u-officer"


def test_the_dashboard_shows_each_of_the_four_marks(portfolio):
    db, saved = portfolio
    rows = call(db, "regimes.dashboard")
    mine = {values["app"] for values in saved.values()}
    found = {mark for row in rows["items"] if row["application_id"] in mine for mark in row["marks"].values()}
    assert found == {"out_of_compliance", "attention", "in_compliance", "not_applicable"}


def test_truth_in_lending_does_not_apply_to_a_farm_loan(portfolio):
    assert status_of(portfolio, "15-missing-fact", "reg_z_trid")["mark"] == "not_applicable"


@pytest.mark.spec("041")
@pytest.mark.operation("reports.classification")
def test_portfolio_classification_reconciles_independent_booked_amounts(portfolio):
    """The fictional booked farm and home carry 315,000 and 186,000 respectively."""
    db, _ = portfolio
    report = call(db, "reports.classification")
    assert report["classes"] == {
        "farm_operation": "315000.00",
        "processing_marketing": "0.00",
        "other_identified": "0.00",
    }
    assert report["unclassified"] == "186000.00"
    assert report["total"] == "501000.00"
    assert report["missing_principal"] == []
    assert report["reconciled"] is True

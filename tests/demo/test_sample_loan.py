"""The sample loan of the demonstration portfolio: John and Mary Smith, application A-2026-0002.

The loan is the example loan for documents and demonstrations. Its facts come from the sample narrative of the
Compliance repository. The page `SAMPLE_LOAN.md` and the walk `sample-loan` name the results that these tests prove.
"""

import json
from decimal import Decimal
from pathlib import Path

import pytest

from los.cli import main
from los.demo import run_portfolio
from los.demo.runner import DEFAULT_PORTFOLIO, ID_SEED
from los.operations import call_operation, open_session
from los.types import fixed_ids, new_id

NUMBER = "A-2026-0002"
FILE = "20-sample-loan"
# These rows give the earliest date of an act. A date in the past is not a late duty.
WAITING_PERIODS = ("DL-02", "DL-05", "DL-14 waiting", "DL-16 waiting")


def call(db: Path, name: str, user: str = "u-comp", **parts) -> dict:
    with open_session(db) as session:
        outcome = call_operation(session, user, name, **parts)
    assert outcome.ok, outcome.data
    return outcome.data


@pytest.fixture(scope="module")
def loan(tmp_path_factory):
    """One database with the whole portfolio. Return the database, the application ID and the overview."""
    db = tmp_path_factory.mktemp("sample") / "los.sqlite3"
    assert main(["load", "--db", str(db)]) == 0
    saved = run_portfolio(db)
    app = saved[FILE]["app"]
    return db, app, call(db, "applications.get", path={"application_id": app})


def of_application(loan, name: str, user: str = "u-comp") -> dict:
    db, app, _overview = loan
    return call(db, name, user, path={"application_id": app})


def outcomes(loan) -> dict[str, set[str]]:
    found: dict[str, set[str]] = {}
    for item in of_application(loan, "determinations.list")["items"]:
        found.setdefault(item["rule_id"], set()).add(item["outcome"])
    return found


def test_the_sample_loan_has_its_number_and_its_two_applicants(loan):
    _db, _app, overview = loan
    assert overview["application_number"] == NUMBER
    borrowers = {(p["legal_name"], p["role"], p["liability"], p["signs_note"]) for p in overview["parties"]}
    assert ("John Smith", "applicant", "primary", True) in borrowers
    assert ("Mary Smith", "co_applicant", "primary", True) in borrowers


def test_the_number_of_no_other_application_changed(loan, tmp_path):
    """The sample loan is received in 2026, so each application of 2027 keeps the number that the walks name."""
    db, _app, _overview = loan
    with_loan = {item["application_number"] for item in call(db, "applications.list")["items"]}
    others = tmp_path / "portfolio"
    others.mkdir()
    for path in DEFAULT_PORTFOLIO.glob("*.json"):
        if path.stem != FILE:
            (others / path.name).write_bytes(path.read_bytes())
    plain = tmp_path / "los.sqlite3"
    assert main(["load", "--db", str(plain)]) == 0
    run_portfolio(plain, others)
    without_loan = {item["application_number"] for item in call(plain, "applications.list")["items"]}
    assert with_loan - without_loan == {NUMBER}
    assert without_loan - with_loan == set()


def test_the_terms_are_the_terms_of_the_narrative(loan):
    _db, _app, overview = loan
    (request,) = overview["credit_requests"]
    assert Decimal(request["requested_amount"]) == Decimal("425000.00")
    assert Decimal(request["approved_amount"]) == Decimal("425000.00")
    assert request["term_months"] == 360
    assert request["payment_frequency"] == "monthly"
    steps = json.loads((DEFAULT_PORTFOLIO / f"{FILE}.json").read_text(encoding="utf-8"))
    (pricing,) = (step for step in steps if step["op"] == "applications.price")
    assert pricing["body"]["terms"]["note_rate"] == "7.850"
    assert pricing["body"]["terms"]["rate_type"] == "fixed"
    purposes = {item["use_of_proceeds"]: Decimal(item["amount"]) for item in request["purposes"]}
    assert purposes == {"purchase_dwelling": Decimal("325000.00"), "purchase_real_estate": Decimal("100000.00")}


def test_the_property_is_a_home_site_and_farm_land_of_240_acres(loan):
    db, _app, overview = loan
    (request,) = overview["credit_requests"]
    by_type = {item["collateral_type"]: item for item in request["collateral"]}
    assert set(by_type) == {"dwelling_1_4", "farm_real_estate"}
    relied = {}
    for kind, item in by_type.items():
        valuations = call(db, "valuations.list", path={"collateral_id": item["collateral_id"]})["items"]
        (appraisal,) = (v for v in valuations if v.get("valuation_kind") == "appraisal")
        assert appraisal["relied_on_for_decision"] is True and appraisal["value_basis"] == "as_is"
        relied[kind] = Decimal(appraisal["value"])
    assert sum(relied.values()) == Decimal("590000.00")


def test_the_flood_determination_gives_zone_ae_in_the_hazard_area(loan):
    steps = json.loads((DEFAULT_PORTFOLIO / f"{FILE}.json").read_text(encoding="utf-8"))
    (form,) = (step for step in steps if step.get("path", {}).get("child_entity") == "flood_determination")
    assert form["body"]["values"]["flood_zone"] == "ae"
    assert form["body"]["values"]["in_sfha"] == "Y"
    events = of_application(loan, "events.list")["items"]
    (completed,) = (event for event in events if event["event_type"] == "flood_determination_completed")
    duties = of_application(loan, "deadlines.list")["legal"]
    (duty,) = (row for row in duties if row["deadline_id"] == completed["payload"]["deadline_id"])
    assert duty["status"] == "met"


def test_the_rules_give_the_results_that_the_page_names(loan):
    found = outcomes(loan)
    assert found["AR-01"] == {"consumer"}
    assert found["AR-04"] == {"covered"}
    assert found["AR-05"] == {"not_hpml"}
    assert found["AR-12"] == {"in_territory"}
    assert found["AR-14"] == {"ybs"}
    assert found["AR-15"] == {"within_limit"}
    assert found["AR-16"] == {"designated_loan", "no_structure"}
    assert found["AR-20"] == {"covered"}
    assert found["G-03"] == {"joint_intent_proved"}
    # The open question of the narrative: the primary agricultural use of the home site is not on file.
    assert found["AR-08"] == {"indeterminate"}


def test_the_loan_is_approved_and_accepted_and_waits_for_closing(loan):
    _db, _app, overview = loan
    assert overview["status"] == "closing_prep"
    decision = of_application(loan, "decisions.get")
    assert decision["decision"] == "approve" and decision["decided_by"] == ["u-appr1"]


def test_the_closing_check_stops_for_the_flood_insurance(loan):
    closing = of_application(loan, "closing.get")
    assert closing["passed"] is False
    codes = {blocker["code"] for blocker in closing["blockers"]}
    assert "DL-28_NOT_MET" in codes
    flood = [item for item in of_application(loan, "deadlines.list")["legal"] if item["deadline_rule_id"] == "DL-28"]
    assert [item["status"] for item in flood] == ["open"]


def test_no_deadline_of_the_sample_loan_is_late(loan):
    deadlines = of_application(loan, "deadlines.list")
    rows = deadlines["legal"] + deadlines["internal_warnings"]
    assert rows
    assert [row for row in rows if row["status"] in ("missed", "overdue")] == []
    late = [
        row
        for row in rows
        if row["status"] == "open"
        and row["due_at"]
        and row["due_at"] < "2027-03-03"
        and row["deadline_rule_id"] not in WAITING_PERIODS
    ]
    assert late == []


def test_the_ids_of_the_portfolio_are_the_same_in_each_build(loan):
    # The Loan Estimate shows the ID of the credit request as "Loan ID #".
    # A random ID changes that notice in each build.
    _db, app, overview = loan
    with fixed_ids(ID_SEED):
        sequence = {new_id() for _ in range(200_000)}
    requests = [item["credit_request_id"] for item in overview["credit_requests"]]
    assert requests
    for value in (app, *requests):
        assert value in sequence, value

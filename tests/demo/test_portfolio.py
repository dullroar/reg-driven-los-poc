"""The demonstration portfolio: its stages of the work and its two runs (finding F-02)."""

import ast
import json
from pathlib import Path

import pytest

from los.cli import main
from los.demo import DEMO_NOW, PortfolioError, run_portfolio
from los.operations import call_operation, open_session

# The status and the loan officer of each application.
EXPECTED = {
    "01-new-home-loan": ("received", "u-officer"),
    "02-incomplete-notice": ("incomplete", "u-officer2"),
    "03-valuation-ordered": ("underwriting", "u-officer"),
    "04-scored-approve": ("underwriting", "u-officer2"),
    "05-judgmental": ("underwriting", "u-officer2"),
    "06-approved-commitment": ("approved", "u-officer"),
    "07-closing": ("closing_prep", "u-officer2"),
    "08-booked-home": ("booked", "u-officer"),
    "09-booked-farm": ("booked", "u-officer2"),
    "10-denied-scored": ("denied", "u-officer"),
    "11-late-loan-estimate": ("underwriting", "u-officer"),
    "12-late-action-notice": ("denied", "u-officer2"),
    "13-flood-no-insurance": ("closing_prep", "u-officer"),
    "14-deadline-near": ("received", "u-officer2"),
    "15-missing-fact": ("underwriting", "u-officer"),
    "16-hpml": ("underwriting", "u-officer2"),
    "17-over-lending-limit": ("underwriting", "u-officer"),
    "18-override-waits": ("underwriting", "u-officer"),
    "19-fictional-mla-screen": ("received", "u-officer"),
    "20-sample-loan": ("closing_prep", "u-officer"),
}

# These rows give the earliest date of an act. A date in the past is not a late duty.
WAITING_PERIODS = ("DL-02", "DL-05", "DL-14 waiting", "DL-16 waiting")
# These applications are late on purpose. `test_compliance_marks.py` checks them.
LATE_ON_PURPOSE = ("11-late-loan-estimate", "12-late-action-notice")


def build(db: Path) -> dict:
    assert main(["load", "--db", str(db)]) == 0
    return run_portfolio(db)


def call(db: Path, name: str, user: str = "u-comp", **parts) -> dict:
    with open_session(db) as session:
        outcome = call_operation(session, user, name, **parts)
    assert outcome.ok, outcome.data
    return outcome.data


def of_application(db: Path, name: str, application_id: str, user: str = "u-comp") -> dict:
    return call(db, name, user, path={"application_id": application_id})


@pytest.fixture(scope="module")
def portfolio(tmp_path_factory):
    """One database with the portfolio. The tests of this module only read it."""
    db = tmp_path_factory.mktemp("demo") / "los.sqlite3"
    saved = build(db)
    return db, {name: values["app"] for name, values in saved.items()}, saved


def summary(db: Path, apps: dict) -> dict:
    """The number, the status and the determinations of each application."""
    listed = {item["application_id"]: item for item in call(db, "applications.list")["items"]}
    return {
        name: (
            listed[app]["application_number"],
            listed[app]["status"],
            sorted(
                (item["rule_id"], item["outcome"]) for item in of_application(db, "determinations.list", app)["items"]
            ),
        )
        for name, app in apps.items()
    }


def test_each_application_has_its_stage_and_its_officer(portfolio):
    db, apps, _ = portfolio
    listed = {item["application_id"]: item for item in call(db, "applications.list")["items"]}
    found = {name: (listed[app]["status"], listed[app]["assigned_officer_user_id"]) for name, app in apps.items()}
    assert found == EXPECTED
    for app in apps.values():
        assert listed[app]["assigned_csr_user_id"] == "u-csr"


def test_the_clock_ends_at_the_demonstration_date(portfolio):
    db, _, _ = portfolio
    assert call(db, "system.about")["now"] == DEMO_NOW


def test_no_legal_deadline_of_the_portfolio_is_overdue_or_missed(portfolio):
    db, apps, _ = portfolio
    late = [
        (name, row["deadline_rule_id"], row["due_at"], row["status"])
        for name, app in apps.items()
        if name not in LATE_ON_PURPOSE
        for row in of_application(db, "deadlines.list", app)["legal"]
        if row["deadline_rule_id"] not in WAITING_PERIODS
        and (row["status"] == "missed" or (row["status"] == "open" and (row["due_at"] or "9") < DEMO_NOW[:10]))
    ]
    assert late == [], "\n".join(str(item) for item in late)


def test_the_incomplete_application_has_its_notice(portfolio):
    db, apps, _ = portfolio
    events = of_application(db, "events.list", apps["02-incomplete-notice"])["items"]
    assert "notice_of_incompleteness_sent" in {event["event_type"] for event in events} or "EV-07" in {
        event["event_type"] for event in events
    }


def test_the_valuation_waits_for_the_appraiser(portfolio):
    db, _, saved = portfolio
    mine = call(db, "valuations.mine", "u-appraiser")
    wanted = saved["03-valuation-ordered"]["valuation"]
    (item,) = [item for item in mine["items"] if item["valuation_id"] == wanted]
    assert not item.get("complete")


def test_the_scored_application_waits_for_a_decision(portfolio):
    db, apps, saved = portfolio
    card = call(db, "underwriting.scorecard", path={"credit_request_id": saved["04-scored-approve"]["request"]})
    assert (card["recommendation"], card["scores"][0]["score"]) == ("approve", 760)
    with open_session(db) as session:
        path = {"application_id": apps["04-scored-approve"]}
        assert call_operation(session, "u-comp", "decisions.get", path=path).status == 404


@pytest.mark.spec("AR-22")
@pytest.mark.parametrize("case", ["04-scored-approve", "11-late-loan-estimate"])
def test_ability_review_has_current_versioned_dti(portfolio, case):
    db, _, saved = portfolio
    values = saved[case]
    path = {"credit_request_id": values["request"]}
    dti = call(db, "underwriting.preview_dti", "u-uw1", path=path)
    atr = call(db, "underwriting.preview_atr", "u-uw1", path=path)
    assert dti["calculation_id"] == values["dti_version"] and not dti["stale"]
    assert atr["evidence_id"] and atr["conclusion"] == "can_repay"


@pytest.mark.spec("N-08")
@pytest.mark.parametrize("user", ["u-csr", "u-officer2"])
def test_disclosure_deadline_near_has_complete_estimate_and_each_role_can_send(portfolio, tmp_path, user):
    import shutil

    db, _, saved = portfolio
    copy = tmp_path / "portfolio.sqlite3"
    shutil.copy2(db, copy)
    values = saved["14-deadline-near"]
    path = {"application_id": values["app"], "notice_id": "N-08-LE"}
    listing = call(copy, "notices.applicable", user, path={"application_id": values["app"]})
    assert all(item["notice_id"] != "N-08-LE" for item in listing["sent"])
    preview = call(copy, "notices.preview", user, path=path, query={"credit_request_id": values["request"]})
    assert preview["data_snapshot"]["credit_request_id"] == values["request"]
    assert "Loan Estimate" in preview["text"] and "Projected Payments" in preview["text"]
    sent = call(
        copy,
        "notices.send",
        user,
        path=path,
        body={"credit_request_id": values["request"], "recipient_party_id": values["party"], "method": "in_person"},
    )
    assert sent["communication_ids"]


def test_the_commitment_waits_after_the_notice_of_action(portfolio):
    db, apps, _ = portfolio
    assert of_application(db, "decisions.get", apps["06-approved-commitment"])["notice"]["sent"] is True


def test_one_condition_before_closing_is_open(portfolio):
    db, apps, _ = portfolio
    closing = of_application(db, "closing.get", apps["07-closing"])
    assert [item["code"] for item in closing["blockers"]] == ["DL-26_NOT_MET"]


def test_the_booked_home_loan_has_its_disclosures_and_its_register_row(portfolio):
    db, apps, saved = portfolio
    register = call(db, "hmda.quarter", path={"quarter": "2027Q1"})
    assert saved["08-booked-home"]["request"] in json.dumps(register)
    events = of_application(db, "events.list", apps["08-booked-home"])["items"]
    text = json.dumps(events)
    for part in ("N-03", "N-08-LE", "N-08-CD", "appraisal_copy_delivered"):
        assert part in text


@pytest.mark.spec("N-08")
def test_loan_estimate_portfolio_stores_dated_prepaid_interest_and_escrow(portfolio):
    db, _, saved = portfolio
    cases = [
        ("07-closing", "2027-02-22", 27, "962.01", None),
        ("08-booked-home", "2027-02-22", 30, "974.59", None),
        ("13-flood-no-insurance", "2027-02-22", 17, "522.58", "572.00"),
        ("16-hpml", "2027-02-23", 3, "125.47", "560.00"),
    ]
    for name, issued, days, prepaid, escrow in cases:
        values = saved[name]
        communication = call(db, "notices.communication", path={"communication_id": values["estimate"]})
        snapshot = communication["data_snapshot"]
        assert snapshot["credit_request_id"] == values["request"]
        assert snapshot["date_issued"] == issued
        assert snapshot["prepaid_interest"]["days"] == days
        assert snapshot["prepaid_interest"]["amount"] == prepaid
        assert snapshot["calculation_input_fact_ids"]
        if escrow is None:
            assert "initial_escrow" not in snapshot
        else:
            assert snapshot["initial_escrow"]["exact_total"] == escrow
        assert "Aggregate Adjustment" not in communication["content"]


@pytest.mark.spec("N-08")
@pytest.mark.parametrize(
    ("case", "prepaid", "closing_date"),
    [("07-closing", "962.01", "2027-03-05"), ("08-booked-home", "974.59", "2027-03-02")],
)
def test_closing_disclosure_portfolio_records_the_actual_settlement_and_comparison(
    portfolio, case, prepaid, closing_date
):
    db, _, saved = portfolio
    values = saved[case]
    communication = call(db, "notices.communication", path={"communication_id": values["closing_disclosure"]})
    snapshot = communication["data_snapshot"]
    assert snapshot["credit_request_id"] == values["request"]
    assert snapshot["loan_estimate_communication_id"] == values["estimate"]
    assert snapshot["settlement_evidence_event_id"] == values["cd_settlement"]
    assert snapshot["settlement"]["closing_date"] == closing_date
    assert snapshot["cd_wait_evidence"]["product"] == "Fixed Rate"
    assert snapshot["cd_wait_evidence"]["prepayment_penalty"] is False
    assert snapshot["cd_wait_evidence"]["prepaid_finance_charge"] == prepaid
    assert f"Prepaid Interest | {prepaid} | 0.00 | 0.00 | 0.00 | 0.00" in communication["content"].splitlines()
    closing_costs = snapshot["cash_to_close_comparison"][0]
    assert closing_costs["key"] == "closing_costs"
    assert closing_costs["estimate_exact"] == closing_costs["final"] == prepaid
    assert closing_costs["changed"] is False


@pytest.mark.spec("N-08")
def test_closing_disclosure_portfolio_contains_documented_fixed_purchase_content(portfolio):
    db, _, saved = portfolio
    case = saved["07-closing"]
    communication = call(db, "notices.communication", path={"communication_id": case["closing_disclosure"]})
    snapshot = communication["data_snapshot"]
    document = snapshot["closing_disclosure"]
    assert document["settlement"]["sale_price"] == "243000.00"
    assert document["loan"]["principal_and_interest"] == "1272.70"
    assert document["projected_payments"]["total_payment"] == "1273"
    assert document["escrow"]["annual_costs"] == "3480.00"
    assert document["costs"]["closing_costs"] == "962.01"
    assert document["borrower_transaction"]["cash"] == "39962.01"
    assert document["seller_transaction"]["cash"] == "243000.00"
    assert document["loan_calculations"]["amount_financed"] == "203037.99"
    assert document["loan_calculations"]["apr"] == snapshot["cd_wait_evidence"]["apr"]
    lines = communication["content"].splitlines()
    assert (
        lines[0] == "This document has the content of the Closing Disclosure, not the page layout of the official form."
    )
    for line in (
        "Closing Disclosure",
        "Date Issued: 2027-02-26",
        "Closing Date: 2027-03-05",
        "Disbursement Date: 2027-03-05",
        "File #: DEMO-CD-07",
        "Sale Price: 243000.00",
        "Seller: Taylor Mercer",
        "Purpose: Purchase",
        "Product: Fixed Rate",
        "Loan Type: Conventional",
        "Monthly Principal & Interest: 1272.70",
        "Prepayment Penalty: No",
        "Balloon Payment: No",
        "Projected Payments",
        "Costs at Closing",
        "Summaries of Transactions",
        "Cash to Close: 39962.01 from the borrower",
        "Cash to Seller: 243000.00",
        "Additional Information About This Loan",
        "Assumption: The lender will not allow assumption of this loan on its original terms.",
        "Demand Feature: No",
        "Late Payment: After 15 days, 5% of the overdue principal and interest.",
        "Negative Amortization: No",
        "Partial Payments: The lender does not accept partial payments.",
        "Escrow Account: No",
        "Estimated Property Costs over Year 1: 3480.00",
        "Loan Calculations",
        "Other Disclosures",
        "Appraisal",
        "Contract Details",
        "Liability after Foreclosure",
        "Refinance",
        "Tax Deductions",
        "Contact Information",
        "Settlement Agent: Fictional County Title Services",
    ):
        assert line in lines


def test_the_booked_home_demonstrates_a_fictional_originator_profile_and_figure_position(portfolio):
    db, _, saved = portfolio
    profiles = call(db, "originators.profiles", path={"user_id": "u-officer"})["items"]
    assert any(row["nmlsr_identifier"] == "2726218" and row["recorded_by"] == "u-comp" for row in profiles)
    register = call(db, "hmda.quarter", path={"quarter": "2027Q1"})
    (row,) = [item for item in register["rows"] if item["credit_request_id"] == saved["08-booked-home"]["request"]]
    assert row["fig_values"]["95"] == ["2726218", ""]
    draft = call(db, "hmda.lar_file", path={"year": "2027"}, query={"draft": "true"})
    assert draft["draft"] is True
    lines = [line.split("|") for line in draft["content"].splitlines()[1:]]
    (exported,) = [line for line in lines if line[2] == row["uli"]]
    assert len(exported) == 110 and exported[94] == "2726218"


@pytest.mark.spec("038")
def test_dti_portfolio_carries_the_booked_home_decision_ratio_into_hmda(portfolio):
    db, _, saved = portfolio
    values = saved["08-booked-home"]
    decision = call(db, "decisions.get", path={"application_id": values["app"]})
    assert decision["dti_reliance"][values["request"]] == {
        "used": True,
        "calculation_id": values["dti_version"],
        "percent": "29.80",
    }
    register = call(db, "hmda.quarter", path={"quarter": "2027Q1"})
    (row,) = [item for item in register["rows"] if item["credit_request_id"] == values["request"]]
    assert row["fig_values"]["80"] == ["29.80", ""]


@pytest.mark.spec("AR-20")
def test_respa_demonstrates_covered_home_and_exempt_farm_without_legal_delivery_claim(portfolio):
    db, apps, saved = portfolio
    for scenario, outcome, mark in (
        ("08-booked-home", "covered", "attention"),
        ("09-booked-farm", "exempt", "not_applicable"),
    ):
        app = apps[scenario]
        rows = of_application(db, "determinations.list", app, "u-exam")["items"]
        (respa,) = [item for item in rows if item["rule_id"] == "AR-20"]
        assert respa["outcome"] == outcome
        assert respa["subject_id"] == saved[scenario]["request"]
        regimes = of_application(db, "regimes.status", app, "u-exam")["regimes"]
        (status,) = [item for item in regimes if item["regime_id"] == "respa"]
        assert status["mark"] == mark


def test_the_farm_company_has_a_young_farmer_among_two_owners(portfolio):
    db, apps, saved = portfolio
    found = of_application(db, "determinations.list", apps["09-booked-farm"])["items"]
    (ybs,) = [item for item in found if item["rule_id"] == "AR-14"]
    detail = call(db, "determinations.get", path={"determination_id": str(ybs["determination_id"])})
    assert "young" in ybs["outcome"] or "young" in json.dumps(detail["details"])
    assert saved["09-booked-farm"]["owner2"] in detail["details"]["qualifying_party_ids"]


def test_the_scored_denial_notice_names_the_score_and_the_bureau(portfolio):
    db, apps, _ = portfolio
    decision = of_application(db, "decisions.get", apps["10-denied-scored"])
    assert decision["decision_basis"] == "scored"
    text = call(db, "notices.communication", path={"communication_id": decision["notice"]["communication_ids"][0]})
    for part in ("610", "Dewey, Scorem & Howe"):
        assert part in text["content"]
    assert len(decision["reasons"]) == 4


def test_two_runs_give_the_same_numbers_statuses_and_determinations(portfolio, tmp_path):
    db, apps, _ = portfolio
    other = tmp_path / "other.sqlite3"
    other_apps = {name: values["app"] for name, values in build(other).items()}
    assert summary(other, other_apps) == summary(db, apps)


def test_a_second_portfolio_is_refused(portfolio, capsys):
    db, _, _ = portfolio
    with pytest.raises(PortfolioError, match="holds a portfolio already"):
        run_portfolio(db)
    assert main(["demo-data", "--db", str(db)]) == 1
    assert "holds a portfolio already" in capsys.readouterr().out


def test_the_command_needs_a_database(tmp_path, capsys):
    assert main(["demo-data", "--db", str(tmp_path / "none.sqlite3")]) == 1
    assert "los load" in capsys.readouterr().out


def test_the_command_runs_the_portfolio(tmp_path, capsys):
    db = tmp_path / "command.sqlite3"
    assert main(["load", "--db", str(db)]) == 0
    assert main(["demo-data", "--db", str(db)]) == 0
    assert f"{len(EXPECTED)} demonstration applications" in capsys.readouterr().out


def test_an_answer_that_is_not_expected_stops_the_run(tmp_path):
    folder = tmp_path / "portfolio"
    folder.mkdir()
    step = {"at": "2027-03-01T09:00:00-06:00", "user": "u-exam", "op": "applications.create"}
    (folder / "bad.json").write_text(json.dumps([{**step, "body": {"channel": "in_person"}}]))
    db = tmp_path / "los.sqlite3"
    assert main(["load", "--db", str(db)]) == 0
    with pytest.raises(PortfolioError, match="bad, step 1 .*expected 200, got 403"):
        run_portfolio(db, folder)


def test_the_package_imports_only_the_operations():
    """The portfolio is a client of the operations, as the screens are."""
    folder = Path(__file__).resolve().parents[2] / "src" / "los" / "demo"
    found = set()
    for path in folder.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ImportFrom):
                found.add(node.module)
            elif isinstance(node, ast.Import):
                found.update(alias.name for alias in node.names)
    inside = {name for name in found if name == "los" or name.startswith("los.")}
    assert inside <= {"los.operations", "los.demo.runner"}


def test_portfolio_saved_values_keep_numeric_type_for_operation_inputs():
    from los.demo.runner import Step, _fill

    step = Step("fixture", 1, "2027-03-01T09:00:00-06:00", "u-officer", "example")
    names = {"deadline": 42, "request": "loan-1"}
    assert _fill(
        {"deadline_id": "{deadline}", "label": "Duty {deadline}", "path": "{request}"}, step, names, preserve_type=True
    ) == {
        "deadline_id": 42,
        "label": "Duty 42",
        "path": "loan-1",
    }


def test_the_flood_determinations_use_their_exact_form_and_building(portfolio):
    db, apps, saved = portfolio
    for name in ("08-booked-home", "13-flood-no-insurance"):
        events = of_application(db, "events.list", apps[name])["items"]
        (completed,) = [event for event in events if event["event_type"] == "flood_determination_completed"]
        payload = completed["payload"]
        assert payload["flood_determination_id"] == saved[name]["sfhdf_form"]
        assert payload["evidence_document_id"] == saved[name]["sfhdf_document"]
        assert payload["deadline_id"] == saved[name]["flood_duty"]
        assert payload["credit_request_id"] == saved[name]["request"]
        (row,) = [
            r
            for r in of_application(db, "deadlines.list", apps[name])["legal"]
            if r["deadline_id"] == payload["deadline_id"]
        ]
        assert row["status"] == "met" and row["satisfied_by_event_id"] == completed["event_id"]

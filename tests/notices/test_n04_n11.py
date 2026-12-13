"""The notices N-04 to N-11: one assertion for each content item that the specification lists (section 8)."""

import json
import re
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

import los.rules.ar12_territory  # noqa: F401 - register AR-12 for the territory notice
from los.clock import INSTITUTION_ZONE
from los.db.loader import load_seed
from los.errors import ControlError, FactError
from los.notices import content
from los.notices.render import render
from los.notices.send import load_notices, record_receipt, send_notice
from los.rules.engine import run_rules
from los.workflow.events import events_of, record_event

APP = "APP1"
CR = "CR1"
DERIVED = {
    "eir",
    "apr",
    "origination_charge_for_eir",
    "included_in_eir",
    "tolerance_bucket",
    "escrow_required",
    "required_coverage",
}
HEADING = re.compile(r"^[A-Z][A-Z ()]+$", re.MULTILINE)


def put(rt, entity, entity_id, attribute, value):
    source = "system_derived" if attribute in DERIVED else "seed"
    rt.store.set(entity, entity_id, attribute, value, source=source, collected_by="u1", change_reason="test change")


def key(rt, table, row_id, **columns):
    now = rt.clock.now().isoformat()
    names = ", ".join(["id", *columns, "created_at", "created_by"])
    marks = ", ".join("?" * (len(columns) + 3))
    rt.conn.execute(
        f"INSERT INTO {table} ({names}) VALUES ({marks}) ",  # noqa: S608 - fixed test names
        (row_id, *columns.values(), now, "u1"),
    )


@pytest.fixture
def app_rt(rt):
    key(rt, "application", APP)
    key(rt, "party", "P1")
    key(rt, "application_party", "AP1", application_id=APP, party_id="P1")
    put(rt, "party", "P1", "legal_name", "Sample Farm LLC")
    key(rt, "credit_request", CR, application_id=APP)
    put(rt, "credit_request", CR, "product_id", "term_real_estate")
    put(rt, "credit_request", CR, "credit_form", "closed_end")
    put(rt, "credit_request", CR, "requested_amount", Decimal("400000.00"))
    put(rt, "credit_request", CR, "term_months", 240)
    put(rt, "credit_request", CR, "payment_frequency", "monthly")
    put(rt, "credit_request", CR, "first_payment_date", date(2027, 5, 1))
    put(rt, "credit_request", CR, "maturity_date", date(2047, 4, 1))
    put(rt, "credit_request", CR, "prepayment_terms", "No penalty after the first year.")
    key(rt, "pricing_terms", "PT1", credit_request_id=CR)
    put(rt, "pricing_terms", "PT1", "rate_type", "fixed")
    put(rt, "pricing_terms", "PT1", "note_rate", Decimal("7.250"))
    put(rt, "pricing_terms", "PT1", "eir", Decimal("7.612"))
    put(rt, "pricing_terms", "PT1", "apr", Decimal("7.500"))
    put(rt, "pricing_terms", "PT1", "rate_set_date", date(2027, 2, 20))
    key(rt, "stock_purchase", "SP1", credit_request_id=CR)
    put(rt, "stock_purchase", "SP1", "stock_class", "class_c_stock")
    put(rt, "stock_purchase", "SP1", "amount", Decimal("1000.00"))
    put(rt, "stock_purchase", "SP1", "included_in_eir", True)
    for fee_id, fee_type, amount, origination, bucket in (
        ("F1", "origination", "2000.00", True, "zero"),
        ("F2", "appraisal", "750.00", False, "ten_percent_aggregate"),
    ):
        key(rt, "fee", fee_id, credit_request_id=CR)
        put(rt, "fee", fee_id, "fee_type", fee_type)
        put(rt, "fee", fee_id, "amount", Decimal(amount))
        put(rt, "fee", fee_id, "origination_charge_for_eir", origination)
        put(rt, "fee", fee_id, "tolerance_bucket", bucket)
    key(rt, "collateral", "COL1")
    put(rt, "collateral", "COL1", "state", "ST")
    put(rt, "collateral", "COL1", "county_fips", "00001")
    put(rt, "collateral", "COL1", "address", {"line": "100 Example Road", "city": "Sampletown"})
    key(rt, "collateral_link", "CL1", credit_request_id=CR, collateral_id="COL1")
    key(rt, "flood_determination", "FD1", collateral_id="COL1")
    put(rt, "flood_determination", "FD1", "in_sfha", "Y")
    put(rt, "flood_determination", "FD1", "community_participates", "Y")
    put(rt, "flood_determination", "FD1", "flood_zone", "ae")
    put(rt, "flood_determination", "FD1", "escrow_required", True)
    return rt


def adjustable(rt):
    put(rt, "pricing_terms", "PT1", "rate_type", "adjustable")
    put(rt, "pricing_terms", "PT1", "index_name", "sofr")
    put(rt, "pricing_terms", "PT1", "margin", Decimal("2.500"))
    put(rt, "pricing_terms", "PT1", "externally_published_index", True)
    put(rt, "pricing_terms", "PT1", "first_adjust_date", date(2029, 5, 1))
    put(rt, "pricing_terms", "PT1", "adjust_frequency", "annual")
    put(rt, "pricing_terms", "PT1", "periodic_cap", Decimal("2.000"))
    put(rt, "pricing_terms", "PT1", "lifetime_cap", Decimal("5.000"))
    put(rt, "pricing_terms", "PT1", "floor", Decimal("4.000"))
    put(rt, "pricing_terms", "PT1", "adjustment_factors", "Changes of the index and of our cost of funds.")


def text_of(notice_id, data):
    return render(notice_id, data).text


# -- N-04 --------------------------------------------------------------------------------------------


@pytest.mark.spec("N-04")
def test_n04_fixed_rate_prints_each_required_item(app_rt):
    text = text_of("N-04", content.n04_data(app_rt, APP))
    assert "Interest rate: 7.250 percent." in text
    assert "Effective interest rate: 7.612 percent." in text
    assert "Class C stock: 1000.00 (included in the effective interest rate)" in text
    assert "Total required: 1000.00. Included in the effective interest rate: 1000.00." in text
    assert "Origination fee: 2000.00" in text
    assert "Appraisal fee" not in text  # not an origination charge for the EIR
    assert "The required stock is at risk. It can be retired only at the discretion of the board" in text
    assert "Option: Term real estate loan" in text
    assert "Term: 240 months" in text
    assert "No penalty after the first year." in text
    assert "Your rights with this option:" in text
    assert "ADJUSTABLE RATE" not in text


@pytest.mark.spec("N-04")
def test_n04_has_no_unrelated_section(app_rt):
    text = text_of("N-04", content.n04_data(app_rt, APP))
    assert set(HEADING.findall(text)) == {
        "LOAN DISCLOSURE (FARM CREDIT ADMINISTRATION RULES)",
        "INTEREST RATE",
        "STOCK OR PARTICIPATION CERTIFICATES",
        "ORIGINATION CHARGES INCLUDED IN THE EFFECTIVE INTEREST RATE",
        "LOAN OPTIONS",
    }
    adjustable(app_rt)
    text = text_of("N-04", content.n04_data(app_rt, APP))
    assert set(HEADING.findall(text)) >= {"ADJUSTABLE RATE"}
    assert len(set(HEADING.findall(text))) == 6


@pytest.mark.spec("N-04")
def test_n04_adjustable_rate_prints_the_change_terms(app_rt):
    adjustable(app_rt)
    text = text_of("N-04", content.n04_data(app_rt, APP))
    assert "The first change can be on 2029-05-01." in text
    assert "the rate can change Annual." in text
    assert "Index: SOFR. Margin: 2.500 percent." in text
    assert "by at most 2.000 percentage points at one change" in text
    assert "by at most 5.000 percentage points over the life of the loan" in text
    assert "can not fall below 4.000 percent" in text
    assert "Factors that we may consider when the rate changes: Changes of the index and of our cost of funds." in text
    assert "You can ask us for the index information" in text
    assert "written notice of a rate change" in text


@pytest.mark.spec("N-04")
def test_n04_internal_index_has_no_external_index_text(app_rt):
    adjustable(app_rt)
    put(app_rt, "pricing_terms", "PT1", "externally_published_index", False)
    text = text_of("N-04", content.n04_data(app_rt, APP))
    assert "index information" not in text


@pytest.mark.spec("N-04")
def test_n04_without_the_eir_stops(app_rt):
    key(app_rt, "application", "APP2")
    key(app_rt, "credit_request", "CR9", application_id="APP2")
    key(app_rt, "pricing_terms", "PT9", credit_request_id="CR9")
    put(app_rt, "pricing_terms", "PT9", "rate_type", "fixed")
    put(app_rt, "pricing_terms", "PT9", "note_rate", Decimal("7.000"))
    put(app_rt, "credit_request", "CR9", "product_id", "term_real_estate")
    put(app_rt, "credit_request", "CR9", "requested_amount", Decimal("1.00"))
    put(app_rt, "credit_request", "CR9", "term_months", 12)
    put(app_rt, "credit_request", "CR9", "payment_frequency", "monthly")
    with pytest.raises(FactError):
        content.n04_data(app_rt, "APP2")


# -- N-05, N-10 --------------------------------------------------------------------------------------


@pytest.mark.spec("N-05")
def test_n05_prints_each_required_item(app_rt):
    text = text_of("N-05", content.n05_data(app_rt, APP))
    assert "You may ask us to review the interest rate that we charge you." in text
    assert "we will review the rate. We will explain the basis of the rate to you in writing." in text
    assert "how your credit status may be improved" in text


@pytest.mark.spec("N-05")
def test_n05_does_not_apply_without_differential_rates(app_rt):
    app_rt.conn.execute("UPDATE parameter SET value = 'false' WHERE parameter = 'offers_differential_rates'")
    with pytest.raises(ControlError):
        content.n05_data(app_rt, APP)


@pytest.mark.spec("N-10")
def test_n10_prints_each_required_item(app_rt):
    text = text_of("N-10", content.n10_data(app_rt, APP))
    assert "requests this information to monitor our compliance" in text
    assert "It is voluntary." in text
    assert "note them by observation or by your surname" in text
    assert "ethnicity, race and sex" in text
    assert "in person" in text


# -- N-06, N-07 --------------------------------------------------------------------------------------


def escrow_result(rt, link, required, notice, *, outcome="designated_loan"):
    now = rt.clock.now().isoformat()
    rt.conn.execute(
        "UPDATE determination SET superseded_at = ? WHERE rule_id = 'AR-16' AND subject_id = ?", (now, link)
    )
    rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, evaluated_at)"
        " VALUES ('AR-16', '1', 'collateral_link', ?, ?, ?, ?)",
        (
            link,
            outcome,
            json.dumps(
                {"escrow_required": required, "escrow_notice_required": notice, "escrow_notice_conditional": False}
            ),
            now,
        ),
    )


@pytest.mark.spec("N-06")
def test_n06_prints_each_required_item(app_rt):
    text = text_of("N-06", content.n06_data(app_rt, APP))
    assert "WARNING: The building on this property is in a special flood hazard area (flood zone: Zone AE)." in text
    assert "Purchase requirement:" in text
    assert "at least the lesser of the loan balance and the NFIP maximum" in text
    assert "You can buy flood insurance from the NFIP. You can also buy it from a private insurer." in text
    assert "We encourage you to compare policies" in text
    assert "Federal disaster relief assistance may be available" in text
    assert "100 Example Road" in text


@pytest.mark.spec("N-06")
def test_n06_with_a_community_outside_the_nfip(app_rt):
    put(app_rt, "flood_determination", "FD1", "community_participates", "N")
    text = text_of("N-06", content.n06_data(app_rt, APP))
    assert "does not take part in the NFIP" in text
    assert "may not be available" in text


@pytest.mark.spec("N-06")
def test_n06_needs_a_collateral_in_a_flood_hazard_area(app_rt):
    put(app_rt, "flood_determination", "FD1", "in_sfha", "N")
    with pytest.raises(ControlError):
        content.n06_data(app_rt, APP)


@pytest.mark.spec("N-06", "AR-16")
def test_flood_notice_names_current_forms_for_each_building(app_rt):
    for structure in ("BUILDING1", "BUILDING2", "BUILDING3", "OTHER"):
        key(app_rt, "structure", structure, collateral_id="COL1")
    put(app_rt, "structure", "OTHER", "structure_kind", "other")
    # This unscoped form is newer but cannot replace a building's individual determination.
    put(app_rt, "flood_determination", "FD1", "determination_date", date(2027, 3, 5))
    for form, structure, zone, sfha, participates, day in (
        ("FD2", "BUILDING1", "ae", "Y", "Y", 1),
        ("FD3", "BUILDING2", "ve", "Y", "N", 2),
        ("FD4", "BUILDING3", "a", "Y", "Y", 1),
        ("FD5", "BUILDING3", "x", "N", "Y", 3),
        ("FD6", "OTHER", "ah", "Y", "Y", 1),
    ):
        key(app_rt, "flood_determination", form, collateral_id="COL1")
        put(app_rt, "flood_determination", form, "structure_id", structure)
        put(app_rt, "flood_determination", form, "flood_zone", zone)
        put(app_rt, "flood_determination", form, "in_sfha", sfha)
        put(app_rt, "flood_determination", form, "community_participates", participates)
        put(app_rt, "flood_determination", form, "determination_date", date(2027, 3, day))

    data = content.n06_data(app_rt, APP)
    assert data["credit_request_id"] == CR
    assert [(row["structure_id"], row["determination_id"]) for row in data["flood_buildings"]] == [
        ("BUILDING1", "FD2"),
        ("BUILDING2", "FD3"),
    ]
    text = text_of("N-06", data)
    assert "(flood zone: Zone AE). The community takes part" in text
    assert "(flood zone: Zone VE). The community does not take part" in text
    assert "Each of those buildings must be covered" in text
    (communication_id,) = send_notice(
        app_rt, APP, "N-06", recipient_party_ids=["P1"], method="us_mail", by="u1", data=data
    )
    stored = app_rt.conn.execute(
        "SELECT template_version, data_snapshot FROM communication WHERE communication_id = ?", (communication_id,)
    ).fetchone()
    assert stored["template_version"] == "2"
    assert json.loads(stored["data_snapshot"])["flood_buildings"] == data["flood_buildings"]


@pytest.mark.spec("N-06", "AR-16")
def test_flood_notice_does_not_guess_order_for_undated_forms(app_rt):
    key(app_rt, "flood_determination", "FD2", collateral_id="COL1")
    put(app_rt, "flood_determination", "FD2", "determination_date", date(2027, 2, 1))
    with pytest.raises(FactError, match="dates to choose the current flood determination"):
        content.n06_data(app_rt, APP)


@pytest.mark.spec("N-06")
def test_n06_receipt_of_the_borrower_is_recorded(app_rt):
    ids = send_notice(
        app_rt,
        APP,
        "N-06",
        recipient_party_ids=["P1"],
        method="us_mail",
        by="u1",
        data=content.n06_data(app_rt, APP),
    )
    when = datetime(2027, 3, 4, 10, 0, tzinfo=ZoneInfo(INSTITUTION_ZONE))
    record_receipt(app_rt, ids[0], when, "actual", by="u1")
    (event,) = events_of(app_rt, APP, "notice_received:N-06")
    assert event.payload["communication_id"] == ids[0]
    row = app_rt.conn.execute("SELECT received_at FROM communication WHERE communication_id = ?", (ids[0],)).fetchone()
    assert row["received_at"] is not None


@pytest.mark.spec("N-07")
def test_n07_prints_the_model_clause_in_substance(app_rt):
    escrow_result(app_rt, "CL1", True, True)
    text = text_of("N-07", content.n07_data(app_rt, APP))
    assert "Federal law requires us to escrow the premiums and fees for the flood insurance" in text
    assert "We will collect these amounts with your loan payments" in text
    assert "escrow account" in text


@pytest.mark.spec("N-07")
def test_n07_goes_out_only_when_escrow_is_required(app_rt):
    put(app_rt, "flood_determination", "FD1", "escrow_required", False)
    escrow_result(app_rt, "CL1", False, False)
    with pytest.raises(ControlError):
        content.n07_data(app_rt, APP)


@pytest.mark.spec("N-07", "AR-16")
def test_n07_reads_the_latest_flood_determination(rt):
    load_seed(rt.conn, rt.catalog, rt.store, Path(__file__).resolve().parents[2] / "data" / "seed")
    app, request = "s06-app-1", "s06-cr-1"
    run_rules(rt, app, by="u1")
    assert content.n07_data(rt, app, request)["required_properties"]
    key(rt, "flood_determination", "FD2", collateral_id="s06-col-1")
    put(rt, "flood_determination", "FD2", "structure_id", "s06-building-1")
    put(rt, "flood_determination", "FD2", "determination_date", date(2027, 2, 25))
    with pytest.raises(ControlError):  # the prior rule result does not establish the new form
        content.n07_data(rt, app, request)
    run_rules(rt, app, by="u1")
    with pytest.raises(ControlError):  # the new form has no result yet
        content.n07_data(rt, app, request)
    put(rt, "flood_determination", "FD2", "in_sfha", "N")
    run_rules(rt, app, by="u1")
    with pytest.raises(ControlError):
        content.n07_data(rt, app, request)
    put(rt, "flood_determination", "FD2", "in_sfha", "Y")
    put(rt, "flood_determination", "FD2", "community_participates", "Y")
    put(rt, "flood_determination", "FD2", "flood_zone", "ae")
    run_rules(rt, app, by="u1")
    assert content.n07_data(rt, app, request)["required_properties"]


@pytest.mark.spec("N-07")
def test_n07_names_each_property_that_needs_the_escrow(app_rt):
    escrow_result(app_rt, "CL1", True, True)
    key(app_rt, "collateral", "COL2")
    put(app_rt, "collateral", "COL2", "address", {"line": "200 Example Road"})
    key(app_rt, "collateral_link", "CL2", credit_request_id=CR, collateral_id="COL2")
    key(app_rt, "flood_determination", "FD2", collateral_id="COL2")
    put(app_rt, "flood_determination", "FD2", "escrow_required", True)
    escrow_result(app_rt, "CL2", True, True)
    found = content.n07_data(app_rt, APP)["property"]
    assert "100 Example Road" in found and "200 Example Road" in found


# -- N-08 --------------------------------------------------------------------------------------------


@pytest.mark.spec("N-08")
@pytest.mark.parametrize("notice_id", ["N-08-LE", "N-08-CD"])
def test_n08_summary_sheets_start_with_the_demonstration_line(loan_estimate_original_values, notice_id):
    app_rt = loan_estimate_original_values
    build = content.n08_le_data if notice_id == "N-08-LE" else content.n08_cd_data
    text = text_of(notice_id, build(app_rt, APP))
    if notice_id == "N-08-LE":
        assert (
            text.splitlines()[0]
            == "This document has the content of the Loan Estimate, not the page layout of the official form."
        )
    else:
        assert text.splitlines()[0] == "Summary for the demonstration. This is not the regulatory form."


@pytest.mark.spec("N-08")
def test_n08_loan_estimate_prints_terms_fees_buckets_and_dates(loan_estimate_original_values):
    app_rt = loan_estimate_original_values
    data = content.n08_le_data(app_rt, APP)
    text = text_of("N-08-LE", data)
    lines = text.splitlines()
    assert "Loan Amount: 400000" in lines
    assert "Interest Rate: 7.25%" in lines
    assert "Loan Term: 20 years" in lines
    origination = text.split("Origination Charges:\n", 1)[1].split("Services You Cannot Shop For:", 1)[0]
    shopping = text.split("Services You Can Shop For:\n", 1)[1].split("Total Loan Costs:", 1)[0]
    assert "Origination fee: 2000" in origination.splitlines()
    assert "Appraisal fee: 750" in shopping.splitlines()
    assert "Total Loan Costs: 2750" in lines
    assert data["credit_request_id"] == CR
    assert data["tolerance_charges"] == [
        {"fee_id": "F1", "amount": Decimal("2000.00"), "bucket": "zero"},
        {"fee_id": "F2", "amount": Decimal("750.00"), "bucket": "ten_percent_aggregate"},
    ]
    assert app_rt.store.get("credit_request", CR, "first_payment_date").value == date(2027, 5, 1)
    assert app_rt.store.get("credit_request", CR, "maturity_date").value == date(2047, 4, 1)
    assert "Date Issued: To be entered when mailed or delivered." in lines
    assert "Rate Lock: No" in lines
    assert "Estimated closing costs expire: 2027-03-15T17:00:00-05:00" in lines


@pytest.mark.spec("N-08")
def test_n08_closing_disclosure_prints_terms_fees_buckets_and_dates(app_rt):
    text = text_of("N-08-CD", content.n08_cd_data(app_rt, APP))
    assert "Term: 240 months" in text
    assert "- Appraisal fee: 750.00 (tolerance bucket: Ten percent aggregate)" in text
    assert "Consummation: not yet recorded" in text
    assert "Maturity: 2047-04-01" in text


@pytest.mark.spec("N-08")
def test_n08_events_follow_the_notice_rows(app_rt):
    rows = load_notices(app_rt)
    assert rows["N-08-LE"]["event_on_send"] == "EV-05"
    assert rows["N-08-CD"]["event_on_send"] == "notice_sent:N-08-CD"
    assert rows["N-08-CD"]["event_on_receipt"] == "EV-14"
    for notice_id in ("N-04", "N-05", "N-06", "N-07", "N-09", "N-10", "N-11"):
        assert rows[notice_id]["event_on_send"] == f"notice_sent:{notice_id}"
    assert rows["N-06"]["event_on_receipt"] == "notice_received:N-06"


@pytest.mark.spec("N-08")
def test_n08_send_records_ev_05_for_the_loan_estimate(loan_estimate_ready):
    app_rt = loan_estimate_ready
    send_notice(
        app_rt,
        APP,
        "N-08-LE",
        recipient_party_ids=["P1"],
        method="us_mail",
        by="u1",
        data=content.n08_le_data(app_rt, APP),
    )
    assert len(events_of(app_rt, APP, "EV-05")) == 1


# -- N-09, N-11 --------------------------------------------------------------------------------------


@pytest.mark.spec("N-09")
def test_n09_prints_the_decision_and_the_reasons_in_rank_order(app_rt):
    key(app_rt, "credit_decision", "DEC1", application_id=APP)
    put(app_rt, "credit_decision", "DEC1", "decision", "deny")
    put(app_rt, "credit_decision", "DEC1", "decided_at", datetime(2027, 6, 1, 15, 0, tzinfo=ZoneInfo(INSTITUTION_ZONE)))
    record_event(
        app_rt,
        APP,
        "committee_decision_made",
        by="u1",
        occurred_at=datetime(2027, 6, 2, 10, tzinfo=ZoneInfo(INSTITUTION_ZONE)),
        payload={
            "upheld": True,
            "reasons": [{"rank": 2, "code": "credit_history"}, {"rank": 1, "code": "repayment_capacity"}],
            "decided_by": ["u1"],
        },
    )
    text = text_of("N-09", content.n09_data(app_rt, APP))
    assert "Decision: Denial upheld" in text
    assert "Date of decision: 2027-06-02" in text
    assert text.index("1. ") < text.index("2. ")
    record_event(
        app_rt,
        APP,
        "committee_decision_made",
        by="u1",
        occurred_at=datetime(2027, 6, 3, 10, tzinfo=ZoneInfo(INSTITUTION_ZONE)),
        payload={"upheld": False, "reasons": [], "decided_by": ["u1"]},
    )
    assert "Decision: Denial reversed" in text_of("N-09", content.n09_data(app_rt, APP))


@pytest.mark.spec("N-09")
def test_n09_an_adverse_decision_needs_a_reason(app_rt):
    key(app_rt, "credit_decision", "DEC1", application_id=APP)
    put(app_rt, "credit_decision", "DEC1", "decision", "deny")
    put(app_rt, "credit_decision", "DEC1", "adverse_reasons", [])
    record_event(
        app_rt, APP, "committee_decision_made", by="u1", payload={"upheld": True, "reasons": [], "decided_by": ["u1"]}
    )
    with pytest.raises(FactError):
        content.n09_data(app_rt, APP)


@pytest.mark.spec("N-11")
def test_n11_prints_borrower_location_and_credit_type(app_rt):
    put(app_rt, "application", APP, "notice_recipient_party_id", "P1")
    key(app_rt, "address", "OP1", party_id="P1")
    put(app_rt, "address", "OP1", "address_type", "operations")
    put(app_rt, "address", "OP1", "county_fips", "00002")
    run_rules(app_rt, APP)
    text = text_of("N-11", content.n11_data(app_rt, APP))
    assert "Borrower: Sample Farm LLC" in text
    assert "county code 00002" in text
    assert "00001" not in text
    assert "Type of credit: Closed end (Term real estate loan)" in text


@pytest.mark.spec("N-11")
def test_n11_needs_the_location_of_the_operation(app_rt):
    with pytest.raises(FactError):
        content.n11_data(app_rt, APP)


@pytest.mark.spec("N-04")
def test_a_credit_request_must_be_named_when_there_are_several(app_rt):
    key(app_rt, "credit_request", "CR2", application_id=APP)
    with pytest.raises(FactError):
        content.n04_data(app_rt, APP)


@pytest.fixture
def loan_estimate_ready(rt):
    from tests.services.test_disclosures import build_disclosure_test_application, prepare_loan_estimate_fixed_app

    return prepare_loan_estimate_fixed_app(build_disclosure_test_application(rt))


@pytest.fixture
def loan_estimate_original_values(app_rt):
    """Document the original test's unchanged terms, fees, buckets and dates."""
    import importlib.util

    source = Path(__file__).resolve().parents[2] / "data" / "demo" / "generate_loan_estimate_schedules.py"
    specification = importlib.util.spec_from_file_location("fictional_schedule_fixture", source)
    generator = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(generator)
    from los.operations.loan_estimate import record_loan_estimate_evidence
    from los.operations.originators import record_involvement
    from los.operations.registry import Call
    from los.rules.engine import run_rules
    from los.services import pricing

    put(app_rt, "party", "P1", "party_kind", "individual")
    put(app_rt, "party", "P1", "legal_name", "Fictional Borrower")
    put(app_rt, "application_party", "AP1", "liability", "primary")
    key(app_rt, "address", "LE-ORIGINAL-MAIL", party_id="P1")
    for field, value in {
        "address_type": "mailing",
        "line1": "Example Road",
        "city": "Sampletown",
        "state": "ST",
        "postal_code": "00000",
    }.items():
        put(app_rt, "address", "LE-ORIGINAL-MAIL", field, value)
    for field, value in {
        "collateral_type": "dwelling_1_4",
        "residential_units": 1,
        "occupancy": "principal_residence",
        "has_structure": "Y",
        "address": {"line1": "Property Road", "city": "Sampletown", "state": "ST", "postal_code": "00000"},
    }.items():
        put(app_rt, "collateral", "COL1", field, value)
    put(app_rt, "collateral_link", "CL1", "lien_position", 1)
    key(app_rt, "purpose_allocation", "LE-ORIGINAL-PURPOSE", credit_request_id=CR)
    for field, value in {
        "use_of_proceeds": "purchase_dwelling",
        "amount": Decimal("400000.00"),
        "purpose_class": "personal_family_household",
        "property_improved_or_acquired": "COL1",
    }.items():
        put(app_rt, "purpose_allocation", "LE-ORIGINAL-PURPOSE", field, value)
    put(app_rt, "credit_request", CR, "expected_closing_date", date(2027, 3, 20))
    for fee, section, paid_to, charge, tolerance in (
        (
            "F1",
            "f1",
            "creditor",
            {"cash_comparable_amount": "0", "required_for_credit": True, "real_estate_service": False, "prepaid": True},
            {"kind": "origination", "bona_fide": True, "best_information": True, "estimate_basis": "fictional quote"},
        ),
        (
            "F2",
            "f3",
            "third_party",
            {"cash_comparable_amount": "750.00", "prepaid": True},
            {
                "kind": "service",
                "service": "Appraisal",
                "required": True,
                "may_shop": True,
                "payee": "third_party",
                "bona_fide": True,
                "best_information": True,
                "estimate_basis": "fictional quote",
                "list_delivered": False,
                "selected_off_list": False,
                "selected_by_consumer": True,
                "no_list_evidence": "Fictional list not delivered.",
            },
        ),
    ):
        put(app_rt, "fee", fee, "paid_by", "applicant")
        put(app_rt, "fee", fee, "paid_to_category", paid_to)
        put(app_rt, "fee", fee, "disclosure_section", section)
        put(app_rt, "fee", fee, "finance_charge_evidence", charge)
        put(app_rt, "fee", fee, "tolerance_evidence", tolerance)
        pricing.derive_fee_flags(app_rt, fee, by="u1")
    request_step = {
        "op": "applications.add_credit_request",
        "body": {"facts": {"requested_amount": "400000.00", "term_months": 240, "payment_frequency": "monthly"}},
    }
    date_step = {
        "op": "facts.record",
        "body": {
            "values": {
                "expected_closing_date": "2027-03-20",
                "first_payment_date": "2027-05-01",
                "maturity_date": "2047-04-01",
            }
        },
    }
    pricing_step = {
        "op": "applications.price",
        "body": {"terms": {"note_rate": "7.250", "rate_type": "fixed", "accrual_basis": "actual_365"}},
    }
    evidence = generator.payload([request_step, date_step, pricing_step], pricing_step)
    evidence["calculation_evidence"]["fee_allocations"] = [
        {"fee_id": "F1", "borrower_amount": "2000.00", "financed": False, "prepaid": True},
        {"fee_id": "F2", "borrower_amount": "750.00", "financed": False, "prepaid": True},
    ]
    prepaid = Decimal(evidence["calculation_evidence"]["prepaid_interest"]) + Decimal("2000")
    evidence["apr_schedule"]["prepaid_finance_charges"] = str(prepaid)
    evidence["apr_schedule"]["advances"][0]["net"] = str(Decimal("400000") - prepaid)
    run_rules(app_rt, APP, by="u1")
    terms_id = pricing.price(app_rt, CR, {"accrual_basis": "actual_365", **evidence}, by="u1")
    from los.services.pricing import _dated_schedule_apr, _fee_total

    paid_at_closing = _fee_total(app_rt, CR, "finance_charge", prepaid_only=True) + Decimal(
        evidence["calculation_evidence"]["prepaid_interest"]
    )
    calculated_apr = _dated_schedule_apr(
        evidence["apr_schedule"],
        Decimal("400000"),
        paid_at_closing,
        app_rt.store.current("pricing_terms", terms_id),
        app_rt.store.current("credit_request", CR),
    )
    app_rt.store.set(
        "pricing_terms",
        terms_id,
        "apr",
        calculated_apr,
        source="system_derived",
        collected_by="u1",
        change_reason="Calculated from documented fictional cash flows.",
    )
    app_rt.conn.execute(
        "INSERT INTO app_user (user_id, display_name, roles) VALUES (?, ?, ?)",
        ("notice-officer", "Fictional Officer", '["loan_officer"]'),
    )
    key(app_rt, "document", "LE-ORIGINAL-DOC")
    path = {"application_id": APP, "credit_request_id": CR}
    involvement = record_involvement(
        Call(
            app_rt,
            {"user_id": "u1"},
            path,
            body={
                "originator_user_id": "notice-officer",
                "nmlsr_identifier": "123456",
                "reporting_basis": {
                    "source": "fictional origination record",
                    "effective_from": "2027-01-01",
                    "assessed_on": "2027-03-01",
                    "acted_as_mlo": True,
                    "primary_responsibility": True,
                    "identifier_source": "fictional identifier record",
                },
            },
        )
    )["involvement_id"]
    body = {
        "evidence_document_id": "LE-ORIGINAL-DOC",
        "rate_locked": False,
        "cost_offer_expires_at": datetime(2027, 3, 15, 17, tzinfo=ZoneInfo(INSTITUTION_ZONE)),
        "fee_details": [{"fee_id": "F1", "is_points": False}],
        "escrow_required": True,
        "escrow_analysis": {
            "first_payment_date": "2027-05-01",
            "charges": [
                {
                    "kind": "tax",
                    "amount": "1200",
                    "disbursement_date": "2027-05-01",
                    "source": "LE-ORIGINAL-DOC",
                    "deadlines_reviewed": True,
                },
                {
                    "kind": "insurance",
                    "amount": "600",
                    "disbursement_date": "2027-05-01",
                    "source": "LE-ORIGINAL-DOC",
                    "deadlines_reviewed": True,
                },
            ],
            "line_items": [
                {"category": "property_tax", "monthly_amount": "100.00", "months_at_closing": 1},
                {"category": "homeowners_insurance", "monthly_amount": "50.00", "months_at_closing": 1},
            ],
        },
        "transaction": {
            "purchases_property": True,
            "has_seller": True,
            "refinances_same_property": False,
            "new_construction": False,
            "sale_price": "450000",
            "loan_type": "Conventional",
            "product_features": [],
        },
        "contract": {
            "principal_may_increase": False,
            "rate_may_increase": False,
            "payment_may_increase": False,
            "prepayment_penalty": False,
            "balloon_payment": False,
            "payment_changes_other_than_rate": False,
            "seasonal": False,
            "assumable": False,
            "late_days": 15,
            "late_charge": "5",
            "late_charge_unit": "percent",
            "servicing": "retain",
        },
        "contact": {
            "involvement_id": involvement,
            "officer_email": "officer@example.invalid",
            "officer_phone": "555-0100",
            "creditor_identifier_status": "not_assigned",
            "broker_present": False,
        },
        "purchase": {
            "assumed_loans": "0",
            "third_party_payments": "450000",
            "deposit": "0",
            "seller_credits": "0",
            "other_adjustments": "0",
            "specific_lender_credits": "0",
            "general_lender_credits": "0",
            "property_tax_monthly": "100",
            "insurance_monthly": "50",
            "assessments_monthly": "0",
            "tax_basis": "Post-closing assessed value",
            "insurance_basis": "Replacement cost",
            "all_required_settlement_costs_identified": True,
            "appraisal_applies": True,
            "signature_line": False,
            "homeowners_insurance_statement": False,
        },
    }
    record_loan_estimate_evidence(Call(app_rt, {"user_id": "u1"}, path, body=body))
    return app_rt


@pytest.mark.spec("N-05", "DL-25")
def test_n05_rejects_an_oral_send_and_allows_written_delivery(app_rt):
    from los.deadlines.conditions import condition_state
    from los.services.disclosures import send_rate_review_notice

    with pytest.raises(ControlError, match="requires written delivery"):
        send_rate_review_notice(app_rt, APP, by="u1", method="oral")
    assert not events_of(app_rt, APP, "notice_sent:N-05")
    assert condition_state(app_rt, APP, "DL-25") == "open"
    send_rate_review_notice(app_rt, APP, by="u1", method="us_mail")
    assert condition_state(app_rt, APP, "DL-25") == "met"

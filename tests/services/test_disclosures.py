"""Disclosure services: each one builds the data, sends the notice and records the event that a deadline waits for."""

import json
from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest

import los.rules.ar12_territory  # noqa: F401 - register AR-12 for the territory notice
from los.clock import INSTITUTION_ZONE
from los.errors import ControlError, FactError
from los.rules.engine import run_rules
from los.services import disclosures, intake
from los.workflow.events import events_of
from los.workflow.states import transition

APP = "APP1"
CR = "CR1"
USER = "u1"
METHOD = "us_mail"


def put(rt, entity, entity_id, attribute, value):
    source = (
        "system_derived" if attribute in {"eir", "apr", "origination_charge_for_eir", "escrow_required"} else "seed"
    )
    rt.store.set(entity, entity_id, attribute, value, source=source, collected_by=USER, change_reason="test change")


def key(rt, table, row_id, **columns):
    now = rt.clock.now().isoformat()
    names = ", ".join(["id", *columns, "created_at", "created_by"])
    marks = ", ".join("?" * (len(columns) + 3))
    rt.conn.execute(
        f"INSERT INTO {table} ({names}) VALUES ({marks})",  # noqa: S608 - fixed test names
        (row_id, *columns.values(), now, USER),
    )


def at(year, month, day):
    return datetime(year, month, day, 10, 0, tzinfo=ZoneInfo(INSTITUTION_ZONE))


def build_disclosure_test_application(rt):
    """Create the fictional application shared by disclosure tests."""
    key(rt, "application", APP)
    for party, link in (("P1", "AP1"), ("P2", "AP2"), ("P3", "AP3")):
        key(rt, "party", party)
        key(rt, "application_party", link, application_id=APP, party_id=party)
        put(rt, "party", party, "legal_name", f"Sample Party {party}")
    put(rt, "application_party", "AP1", "liability", "primary")
    put(rt, "application_party", "AP2", "liability", "primary")
    put(rt, "application_party", "AP3", "liability", "secondary")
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


@pytest.fixture
def app_rt(rt):
    return build_disclosure_test_application(rt)


def received(rt) -> str:
    """Move the application from `inquiry` to `received`."""
    transition(rt, APP, "received", by=USER)
    return APP


def communications(rt, notice_id):
    rows = rt.conn.execute(
        "SELECT recipient_party_id, is_copy, received_at FROM communication WHERE template_id = ? ORDER BY rowid",
        (notice_id,),
    )
    return [tuple(row) for row in rows.fetchall()]


def test_the_designated_recipient_comes_first_then_the_other_primary_applicants(app_rt):
    assert disclosures.recipients_of(app_rt, APP) == ["P1", "P2"]
    put(app_rt, "application", APP, "notice_recipient_party_id", "P2")
    assert disclosures.recipients_of(app_rt, APP) == ["P2", "P1"]


def test_an_application_with_no_party_has_no_recipient(rt):
    key(rt, "application", APP)
    with pytest.raises(FactError):
        disclosures.recipients_of(rt, APP)


@pytest.mark.spec("N-03")
def test_the_appraisal_rights_notice_records_the_event_that_dl13_waits_for(app_rt):
    ids = disclosures.send_appraisal_rights_notice(app_rt, APP, by=USER, method=METHOD)
    assert len(ids) == 2
    assert communications(app_rt, "N-03") == [("P1", 0, None), ("P2", 1, None)]
    assert len(events_of(app_rt, APP, "notice_sent:N-03")) == 1
    assert len(events_of(app_rt, APP, "appraisal_notice_sent")) == 1


@pytest.mark.spec("N-02", "DL-09a", "RR-1")
def test_the_incompleteness_notice_records_the_events_that_the_clocks_wait_for(app_rt):
    intake.mark_incomplete(app_rt, received(app_rt), ["Tax return"], by=USER)
    ids = disclosures.send_incompleteness_notice(app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 3, 5))
    assert len(ids) == 2
    assert len(events_of(app_rt, APP, "notice_sent:N-02")) == 1
    (event,) = events_of(app_rt, APP, "notice_of_incompleteness_sent")  # retention counts from this event
    assert event.occurred_at == at(2027, 3, 5)


@pytest.mark.spec("N-08")
def test_the_loan_estimate_records_ev05_and_its_receipt(loan_estimate_fixed_app):
    app_rt = loan_estimate_fixed_app
    disclosures.send_loan_estimate(app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 3, 1))
    assert len(events_of(app_rt, APP, "EV-05")) == 1
    disclosures.record_loan_estimate_receipt(app_rt, APP, at(2027, 3, 4), by=USER)
    assert communications(app_rt, "N-08-LE")[0][2] is not None
    assert len(events_of(app_rt, APP, "notice_received:N-08-LE")) == 1
    with pytest.raises(FactError, match="waits for a receipt"):
        disclosures.record_loan_estimate_receipt(app_rt, APP, at(2027, 3, 5), by=USER)


@pytest.mark.spec("N-08")
def test_the_closing_disclosure_receipt_records_ev14(app_rt):
    disclosures.send_closing_disclosure(app_rt, APP, by=USER, method=METHOD)
    assert len(events_of(app_rt, APP, "notice_sent:N-08-CD")) == 1
    disclosures.record_closing_disclosure_receipt(app_rt, APP, at(2027, 3, 3), by=USER)
    (event,) = events_of(app_rt, APP, "EV-14")
    assert event.payload["received_at"].startswith("2027-03-03")


@pytest.mark.spec("N-04")
def test_the_fca_disclosure_records_its_send_event(app_rt):
    disclosures.send_fca_disclosure(app_rt, APP, by=USER, method=METHOD)
    assert len(events_of(app_rt, APP, "notice_sent:N-04")) == 1


@pytest.mark.spec("N-05")
def test_the_rate_review_notice_needs_differential_rates(app_rt):
    disclosures.send_rate_review_notice(app_rt, APP, by=USER, method=METHOD)
    assert len(events_of(app_rt, APP, "notice_sent:N-05")) == 1
    app_rt.conn.execute("UPDATE parameter SET value = 'false' WHERE parameter = 'offers_differential_rates'")
    with pytest.raises(ControlError):
        disclosures.send_rate_review_notice(app_rt, APP, by=USER, method=METHOD)


@pytest.mark.spec("N-06", "N-07")
def test_the_flood_notices_and_the_receipt_that_dl27_waits_for(app_rt):
    key(app_rt, "structure", "B1", collateral_id="COL1")
    put(app_rt, "structure", "B1", "structure_kind", "building")
    put(app_rt, "flood_determination", "FD1", "structure_id", "B1")
    details = {
        "notice_required": True,
        "escrow_required": True,
        "escrow_notice_required": True,
        "escrow_notice_conditional": False,
        "local_buildings": [{"structure_id": "B1", "determination_id": "FD1"}],
    }
    app_rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, evaluated_at)"
        " VALUES ('AR-16', '1', 'collateral_link', 'CL1', 'designated_loan', ?, ?)",
        (json.dumps(details), app_rt.clock.now().isoformat()),
    )
    ids06 = disclosures.send_flood_notice(app_rt, APP, by=USER, method=METHOD)
    ids07 = disclosures.send_flood_escrow_notice(app_rt, APP, by=USER, method=METHOD)
    assert disclosures.send_flood_escrow_notice(app_rt, APP, by=USER, method=METHOD) == ids07
    (n06,) = events_of(app_rt, APP, "notice_sent:N-06")
    (n07,) = events_of(app_rt, APP, "notice_sent:N-07")
    assert n06.payload["communication_ids"] == ids06
    assert n06.payload["paired_communication_ids"] == ids07 == n07.payload["communication_ids"]
    assert n06.payload["credit_request_id"] == n07.payload["credit_request_id"] == CR
    assert n06.payload["flood_notice_pair_id"] == n07.payload["flood_notice_pair_id"]
    assert n06.occurred_at == n07.occurred_at
    assert len(events_of(app_rt, APP, "notice_sent:N-07")) == 1
    disclosures.record_flood_notice_receipt(app_rt, APP, at(2027, 3, 8), by=USER)
    (receipt,) = events_of(app_rt, APP, "notice_received:N-06")
    assert receipt.payload["communication_id"] == ids06[0]
    assert receipt.payload["receipt_basis"] == "actual"


@pytest.mark.spec("N-07")
def test_the_escrow_notice_needs_the_escrow_flag(app_rt):
    put(app_rt, "flood_determination", "FD1", "escrow_required", False)
    with pytest.raises(ControlError):
        disclosures.send_flood_escrow_notice(app_rt, APP, by=USER, method=METHOD)
    assert communications(app_rt, "N-07") == []


@pytest.mark.spec("N-11")
def test_the_territory_notice_records_the_fact_that_ar12_reads(app_rt):
    put(app_rt, "application", APP, "notice_recipient_party_id", "P1")
    key(app_rt, "address", "OP1", party_id="P1")
    put(app_rt, "address", "OP1", "address_type", "headquarters")
    put(app_rt, "address", "OP1", "county_fips", "00002")
    run_rules(app_rt, APP)
    with pytest.raises(ControlError, match="institution"):
        disclosures.send_territory_notice(app_rt, APP, by=USER, method=METHOD)
    assert not communications(app_rt, "N-11")
    assert app_rt.store.get("application", APP, "territory_notice_sent_on") is None
    for i in (1, 2):
        key(app_rt, "party", f"L{i}")
        key(app_rt, "application_party", f"PL{i}", application_id=APP, party_id=f"L{i}")
        put(app_rt, "party", f"L{i}", "party_kind", "legal_entity")
        put(app_rt, "application_party", f"PL{i}", "role", "territory_notice_institution")
    disclosures.send_territory_notice(app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 3, 2))
    assert [row[0] for row in communications(app_rt, "N-11")] == ["L1", "L2"]
    assert app_rt.store.get("application", APP, "territory_notice_sent_on").value == date(2027, 3, 2)
    assert len(events_of(app_rt, APP, "notice_sent:N-11")) == 1


@pytest.mark.spec("CAL-2")
def test_mailed_cd_receipt_uses_three_precise_business_days(app_rt):
    disclosures.send_closing_disclosure(app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 3, 9))
    with pytest.raises(FactError, match="2027-03-12"):
        disclosures.record_closing_disclosure_receipt(app_rt, APP, at(2027, 3, 10), by=USER, basis="presumed")
    assert not events_of(app_rt, APP, "EV-14")
    disclosures.record_closing_disclosure_receipt(app_rt, APP, at(2027, 3, 12), by=USER, basis="presumed")
    assert len(events_of(app_rt, APP, "EV-14")) == 1


@pytest.mark.spec("N-10", "MI-1")
def test_monitoring_information_is_requested_only_when_should_request_is_true(app_rt):
    with pytest.raises(ControlError, match="not yet decided"):
        disclosures.request_monitoring_information(app_rt, APP, by=USER, method=METHOD)
    assert communications(app_rt, "N-10") == []
    for rule, details in (("AR-07", '{"monitoring_information_required": true}'), ("AR-08", "{}")):
        app_rt.conn.execute(
            "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details,"
            " evaluated_at) VALUES (?, '1', 'credit_request', ?, 'applies', ?, ?)",
            (rule, CR, details, app_rt.clock.now().isoformat()),
        )
    disclosures.request_monitoring_information(app_rt, APP, by=USER, method=METHOD)
    assert len(events_of(app_rt, APP, "notice_sent:N-10")) == 1


@pytest.mark.spec("DL-30")
def test_the_credit_score_disclosure_refuses_an_oral_delivery(app_rt):
    with pytest.raises(ControlError, match="written"):
        disclosures.send_credit_score_disclosure(app_rt, APP, by=USER, method="oral")
    assert communications(app_rt, "N-13") == []
    assert events_of(app_rt, APP, "risk_based_pricing_notice_sent") == []


@pytest.mark.spec("065")
def test_a_valuation_copy_records_the_event_that_dl14_waits_for(app_rt):
    key(app_rt, "valuation", "VAL1", collateral_id="COL1")
    event = disclosures.deliver_valuation_copy(app_rt, APP, "VAL1", by=USER, method=METHOD)
    assert event.event_type == "appraisal_copy_delivered"
    assert event.payload["valuation_id"] == "VAL1"
    with pytest.raises(FactError):
        disclosures.deliver_valuation_copy(app_rt, APP, "other", by=USER, method=METHOD)


def test_valuation_evidence_records_versions_and_requires_affirmative_evidence(app_rt):
    from los.workflow.events import record_event

    put(app_rt, "application_party", "AP1", "role", "applicant")
    key(app_rt, "valuation", "VAL1", collateral_id="COL1")
    first = record_event(app_rt, APP, "EV-08", by=USER, occurred_at=at(2027, 3, 10), payload={"valuation_id": "VAL1"})
    second = record_event(app_rt, APP, "EV-08", by=USER, occurred_at=at(2027, 3, 17), payload={"valuation_id": "VAL1"})
    waiver = disclosures.record_appraisal_waiver(
        app_rt,
        APP,
        by=USER,
        applicant_party_id="P1",
        waived_at=at(2027, 3, 18),
        form="oral",
        evidence="Call note",
        affirmative=True,
    )
    assert waiver.occurred_at == at(2027, 3, 18)
    assert waiver.payload == {"applicant_party_id": "P1", "form": "oral", "evidence": "Call note", "affirmative": True}
    original = disclosures.record_valuation_copy(
        app_rt,
        APP,
        by=USER,
        valuation_id="VAL1",
        version_event_id=first.event_id,
        recipient_party_id="P1",
        method="us_mail",
        delivered_at=at(2027, 3, 12),
    )
    assert original.payload["received_at"] is None
    revised = disclosures.record_valuation_copy(
        app_rt,
        APP,
        by=USER,
        valuation_id="VAL1",
        version_event_id=second.event_id,
        recipient_party_id="P1",
        method="in_person",
        delivered_at=at(2027, 3, 19),
        received_at=at(2027, 3, 19),
        receipt_evidence="Signed receipt",
        prior_version_event_id=first.event_id,
        revision_description="Corrected spelling",
        no_value_calculation_method_impact=True,
    )
    assert revised.payload["prior_version_event_id"] == first.event_id
    assert revised.payload["receipt_evidence"] == "Signed receipt"
    for changes in (
        {"version_event_id": 9999},
        {"method": "oral"},
        {"delivered_at": at(2027, 3, 16)},
        {"recipient_party_id": "P3"},
        {"received_at": at(2027, 3, 19)},
        {"prior_version_event_id": first.event_id},
    ):
        args = dict(
            by=USER,
            valuation_id="VAL1",
            version_event_id=second.event_id,
            recipient_party_id="P1",
            method="us_mail",
            delivered_at=at(2027, 3, 19),
        )
        args.update(changes)
        with pytest.raises(FactError):
            disclosures.record_valuation_copy(app_rt, APP, **args)
    with pytest.raises(FactError):
        disclosures.record_appraisal_waiver(
            app_rt,
            APP,
            by=USER,
            applicant_party_id="P1",
            waived_at=at(2027, 3, 18),
            form="oral",
            evidence="Call note",
            affirmative=False,
        )
    with pytest.raises(FactError):
        disclosures.record_appraisal_waiver(
            app_rt,
            APP,
            by=USER,
            applicant_party_id="P1",
            waived_at=at(2027, 3, 18),
            form="oral",
            evidence=" ",
            affirmative=True,
        )


@pytest.mark.spec("N-08")
def test_loan_estimate_saved_date_issued_is_the_delivery_date(loan_estimate_fixed_app):
    app_rt = loan_estimate_fixed_app
    issued_at = at(2027, 3, 1)
    identifier = disclosures.send_loan_estimate(app_rt, APP, by=USER, method=METHOD, sent_at=issued_at)[0]
    row = app_rt.conn.execute(
        "SELECT data_snapshot, content FROM communication WHERE communication_id = ?", (identifier,)
    ).fetchone()
    assert json.loads(row["data_snapshot"])["date_issued"] == "2027-03-01"
    assert "Date Issued: 2027-03-01" in row["content"]


@pytest.mark.spec("N-08")
def test_loan_estimate_revision_preserves_original_saved_date(loan_estimate_fixed_app):
    app_rt = loan_estimate_fixed_app
    first = disclosures.send_loan_estimate(app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 3, 1))[0]
    original = app_rt.conn.execute(
        "SELECT content, data_snapshot FROM communication WHERE communication_id = ?", (first,)
    ).fetchone()
    original = tuple(original)
    disclosures.send_loan_estimate(
        app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 3, 5), revision_reason="Updated information"
    )
    again = app_rt.conn.execute(
        "SELECT content, data_snapshot FROM communication WHERE communication_id = ?", (first,)
    ).fetchone()
    assert tuple(again) == original


@pytest.mark.spec("N-08")
def test_loan_estimate_saved_snapshot_keeps_request_identity(loan_estimate_fixed_app):
    app_rt = loan_estimate_fixed_app
    identifier = disclosures.send_loan_estimate(app_rt, APP, by=USER, method=METHOD)[0]
    row = app_rt.conn.execute(
        "SELECT data_snapshot FROM communication WHERE communication_id = ?", (identifier,)
    ).fetchone()
    snapshot = json.loads(row["data_snapshot"])
    assert snapshot["request_id"] == CR
    assert snapshot["credit_request_id"] == CR


@pytest.mark.spec("N-08")
def test_loan_estimate_prints_the_institution_address_parameter(loan_estimate_fixed_app):
    app_rt = loan_estimate_fixed_app
    from los.notices import content
    from los.notices.render import render

    data = content.n08_le_data(app_rt, APP)
    assert data["general"]["creditor_address"] == app_rt.params.get("institution_address", app_rt.clock.today())[0]
    assert data["general"]["creditor_address"] in render("N-08-LE", data).text


@pytest.mark.spec("N-08")
def test_loan_estimate_general_refuses_missing_applicant_mailing_address(app_rt):
    from los.notices.loan_estimate import general_information

    with pytest.raises(FactError, match="Applicants.*mailing address"):
        general_information(app_rt, APP, CR)


@pytest.mark.spec("N-08")
def test_loan_estimate_general_reads_applicants_and_all_property_addresses(app_rt):
    from los.notices.loan_estimate import general_information

    for party in ("P1", "P2"):
        address = f"ADDR-{party}"
        key(app_rt, "address", address, party_id=party)
        for name, value in {
            "address_type": "mailing",
            "line1": "Example Road",
            "city": "Sampletown",
            "state": "ST",
            "postal_code": "00000",
        }.items():
            put(app_rt, "address", address, name, value)
    put(
        app_rt,
        "collateral",
        "COL1",
        "address",
        {
            "line1": "Property Road",
            "city": "Sampletown",
            "state": "ST",
            "postal_code": "00000",
        },
    )
    result = general_information(app_rt, APP, CR)
    assert [person["name"] for person in result["applicants"]] == ["Sample Party P1", "Sample Party P2"]
    assert result["properties"][0]["postal_code"] == "00000"
    put(app_rt, "collateral", "COL1", "address", {"line1": "Property Road", "postal_code": "00000"})
    with pytest.raises(FactError, match="Property.*city and state"):
        general_information(app_rt, APP, CR)
    assert result["creditor_address"] == app_rt.params.get("institution_address", app_rt.clock.today())[0]


@pytest.mark.spec("N-08")
def test_loan_estimate_projected_payment_requires_t06_schedule(app_rt):
    from los.notices.loan_estimate import terms_and_projection

    with pytest.raises(FactError, match="Projected Payments.*calculation evidence"):
        terms_and_projection(app_rt, CR)


@pytest.mark.spec("N-08")
def test_loan_estimate_cost_rows_refuse_fee_without_t03_section(app_rt):
    from los.notices.loan_estimate import cost_rows

    key(app_rt, "fee", "F1", credit_request_id=CR)
    put(app_rt, "fee", "F1", "fee_type", "origination")
    put(app_rt, "fee", "F1", "amount", Decimal("100.49"))
    with pytest.raises(FactError, match="Closing Costs.*disclosure section"):
        cost_rows(app_rt, CR)


@pytest.mark.spec("N-08")
def test_loan_estimate_cost_rows_keep_exact_fee_identity_and_rounded_display(app_rt):
    from los.notices.loan_estimate import cost_rows

    for fee, amount in (("F1", "100.49"), ("F2", "100.49")):
        key(app_rt, "fee", fee, credit_request_id=CR)
        put(app_rt, "fee", fee, "fee_type", "origination")
        put(app_rt, "fee", fee, "amount", Decimal(amount))
        put(app_rt, "fee", fee, "paid_by", "applicant")
        put(app_rt, "fee", fee, "disclosure_section", "f1")
        put(
            app_rt,
            "fee",
            fee,
            "tolerance_evidence",
            {"kind": "origination", "bona_fide": True, "best_information": True, "estimate_basis": "fictional quote"},
        )
        app_rt.store.set("fee", fee, "tolerance_bucket", "zero", source="system_derived", collected_by=USER)
    rows = cost_rows(app_rt, CR)
    assert [line["fee_id"] for line in rows["f1"]["lines"]] == ["F1", "F2"]
    assert rows["f1"]["exact_total"] == Decimal("200.98")
    assert rows["f1"]["display_total"] == Decimal("200")


@pytest.mark.spec("N-08")
def test_loan_estimate_transaction_general_uses_explicit_purpose_and_sale_price(app_rt):
    from los.notices.loan_estimate import transaction_information

    evidence = {
        "purchases_property": True,
        "has_seller": True,
        "refinances_same_property": False,
        "new_construction": False,
        "sale_price": "500000.00",
        "loan_type": "Conventional",
        "product_features": [],
    }
    info = transaction_information(app_rt, CR, evidence)
    assert info["purpose"] == "Purchase"
    assert info["sale_price"] == Decimal("500000.00")
    assert info["loan_term"] == "20 years"
    assert info["product"] == "Fixed Rate"


@pytest.mark.spec("N-08")
def test_loan_estimate_transaction_general_refuses_missing_purpose_fact(app_rt):
    from los.notices.loan_estimate import transaction_information

    with pytest.raises(FactError, match="Purpose.*purchases_property"):
        transaction_information(app_rt, CR, {})


@pytest.mark.spec("N-08")
def test_loan_estimate_arm_refinance_needs_explicit_rate_periods(app_rt):
    from los.notices.loan_estimate import transaction_information

    put(app_rt, "pricing_terms", "PT1", "rate_type", "adjustable")
    evidence = {
        "purchases_property": False,
        "has_seller": False,
        "refinances_same_property": True,
        "new_construction": False,
        "property_value": "450000",
        "loan_type": "Conventional",
        "product_features": [],
        "future_rates_known": False,
        "initial_rate_known": True,
        "first_rate_change_month": 60,
        "adjustment_frequency_months": 12,
    }
    info = transaction_information(app_rt, CR, evidence)
    assert info["purpose"] == "Refinance"
    assert info["product"] == "5/1 Adjustable Rate"
    with pytest.raises(FactError, match="Product.*initial_rate_known"):
        transaction_information(
            app_rt, CR, {key: value for key, value in evidence.items() if key != "initial_rate_known"}
        )
    with pytest.raises(FactError, match="Product.*future_rates_known"):
        transaction_information(
            app_rt, CR, {key: value for key, value in evidence.items() if key != "future_rates_known"}
        )


@pytest.mark.spec("N-08")
def test_loan_estimate_supplemental_transaction_is_documented_and_request_scoped(app_rt):
    from los.operations.loan_estimate import EVIDENCE, record_loan_estimate_evidence
    from los.operations.registry import Call

    key(app_rt, "document", "DOC-LE")
    transaction = {
        "purchases_property": True,
        "has_seller": True,
        "refinances_same_property": False,
        "new_construction": False,
        "sale_price": "500000.00",
        "loan_type": "Conventional",
        "product_features": [],
    }
    call = Call(
        app_rt,
        {"user_id": USER},
        {"application_id": APP, "credit_request_id": CR},
        body={"evidence_document_id": "DOC-LE", "transaction": transaction},
    )
    identifier = record_loan_estimate_evidence(call)["event_id"]
    event = next(item for item in events_of(app_rt, APP, EVIDENCE) if item.event_id == identifier)
    assert event.payload["credit_request_id"] == CR
    assert event.payload["transaction"] == transaction
    assert event.evidence_document_ids == ("DOC-LE",)


@pytest.mark.spec("N-08")
def test_loan_estimate_supplemental_escrow_requires_sourced_analysis(app_rt):
    from los.operations.loan_estimate import EVIDENCE, record_loan_estimate_evidence
    from los.operations.registry import Call

    key(app_rt, "document", "DOC-ANALYSIS")
    key(app_rt, "document", "DOC-TAX")
    evidence = {
        "first_payment_date": "2027-05-01",
        "charges": [
            {
                "kind": "tax",
                "amount": "1200",
                "disbursement_date": "2028-02-01",
                "source": "DOC-TAX",
                "deadlines_reviewed": True,
            }
        ],
    }
    call = Call(
        app_rt,
        {"user_id": USER},
        {"application_id": APP, "credit_request_id": CR},
        body={"evidence_document_id": "DOC-ANALYSIS", "escrow_required": True, "escrow_analysis": evidence},
    )
    identifier = record_loan_estimate_evidence(call)["event_id"]
    event = next(item for item in events_of(app_rt, APP, EVIDENCE) if item.event_id == identifier)
    assert event.payload["escrow_analysis"] == evidence
    assert set(event.evidence_document_ids) == {"DOC-ANALYSIS", "DOC-TAX"}


@pytest.mark.spec("N-08")
def test_loan_estimate_supplemental_escrow_does_not_infer_no_account(app_rt):
    from los.operations.loan_estimate import record_loan_estimate_evidence
    from los.operations.registry import Call

    key(app_rt, "document", "DOC-LE")
    call = Call(
        app_rt,
        {"user_id": USER},
        {"application_id": APP, "credit_request_id": CR},
        body={"evidence_document_id": "DOC-LE", "escrow_required": True},
    )
    with pytest.raises(FactError, match="Escrow.*analysis"):
        record_loan_estimate_evidence(call)


@pytest.mark.spec("N-08")
def test_loan_estimate_assembler_names_missing_supplemental_transaction(app_rt):
    from los.notices.loan_estimate import supplemental_inputs

    with pytest.raises(FactError, match="Purpose.*transaction evidence"):
        supplemental_inputs(app_rt, APP, CR)


@pytest.mark.spec("N-08")
def test_loan_estimate_assembler_reads_documented_request_scoped_inputs(app_rt):
    from los.notices.loan_estimate import supplemental_inputs
    from los.operations.loan_estimate import record_loan_estimate_evidence
    from los.operations.registry import Call

    key(app_rt, "document", "DOC-LE")
    app_rt.conn.execute(
        "INSERT INTO app_user (user_id, display_name, roles) VALUES (?, ?, ?)",
        ("fictional-officer", "Fictional Officer", '["loan_officer"]'),
    )
    key(app_rt, "mortgage_originator_involvement", "INV-1", credit_request_id=CR)
    put(app_rt, "mortgage_originator_involvement", "INV-1", "originator_user_id", "fictional-officer")
    put(app_rt, "mortgage_originator_involvement", "INV-1", "nmlsr_identifier", "123456")
    put(
        app_rt,
        "mortgage_originator_involvement",
        "INV-1",
        "reporting_basis",
        {
            "acted_as_mlo": True,
            "identifier_source": "fictional source",
            "primary_responsibility": True,
            "source": "fictional source",
            "effective_from": "2027-01-01",
            "assessed_on": "2027-02-01",
        },
    )
    body = {
        "evidence_document_id": "DOC-LE",
        "contact": {
            "involvement_id": "INV-1",
            "officer_email": "officer@example.invalid",
            "officer_phone": "555-0100",
            "creditor_identifier_status": "not_assigned",
            "broker_present": False,
        },
        "transaction": {
            "purchases_property": True,
            "has_seller": True,
            "refinances_same_property": False,
            "new_construction": False,
            "sale_price": "500000.00",
            "loan_type": "Conventional",
            "product_features": [],
        },
        "rate_locked": False,
        "cost_offer_expires_at": at(2027, 3, 15),
        "escrow_required": False,
        "purchase": {
            "assumed_loans": "0",
            "third_party_payments": "2000",
            "deposit": "100",
            "seller_credits": "0",
            "other_adjustments": "0",
            "specific_lender_credits": "0",
            "general_lender_credits": "0",
            "property_tax_monthly": "100.25",
            "insurance_monthly": "50.00",
            "assessments_monthly": "0",
            "tax_basis": "Post-closing assessed value",
            "insurance_basis": "Replacement cost",
            "all_required_settlement_costs_identified": True,
            "appraisal_applies": True,
            "signature_line": False,
            "homeowners_insurance_statement": False,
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
    }
    call = Call(app_rt, {"user_id": USER}, {"application_id": APP, "credit_request_id": CR}, body=body)
    record_loan_estimate_evidence(call)
    result = supplemental_inputs(app_rt, APP, CR)
    assert result["transaction"]["purpose"] == "Purchase"
    assert result["lock_evidence"]["rate_locked"] is False
    assert result["escrow_required"] is False
    assert result["contract"]["prepayment_penalty"] is False
    assert result["contact"]["officer_name"] == "Fictional Officer"
    assert result["purchase"]["deposit"] == Decimal("100")
    assert len(result["evidence_event_ids"]) == 6


@pytest.mark.spec("N-08")
def test_loan_estimate_transaction_rejects_untyped_extra_content(app_rt):
    from los.notices.loan_estimate import transaction_information

    evidence = {
        "purchases_property": True,
        "has_seller": True,
        "refinances_same_property": False,
        "new_construction": False,
        "sale_price": "500000",
        "loan_type": "Conventional",
        "product_features": [],
        "printed_totals": "0",
    }
    with pytest.raises(FactError, match="Transaction.*unrecognized"):
        transaction_information(app_rt, CR, evidence)


@pytest.mark.spec("N-08")
def test_loan_estimate_contract_facts_require_explicit_no_penalty_and_balloon(app_rt):
    from los.notices.loan_estimate import contract_information

    facts = {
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
    }
    result = contract_information(facts)
    assert result["prepayment_penalty"] is False
    assert result["adjustable_payment_table"] is False
    assert result["adjustable_rate_table"] is False
    with pytest.raises(FactError, match="Loan Terms.*prepayment_penalty"):
        contract_information({key: value for key, value in facts.items() if key != "prepayment_penalty"})


@pytest.mark.spec("N-08")
def test_loan_estimate_contact_uses_request_originator_and_explicit_creditor_id_status(app_rt):
    from los.notices.loan_estimate import contact_information

    app_rt.conn.execute(
        "INSERT INTO app_user (user_id, display_name, roles) VALUES (?, ?, ?)",
        ("fictional-officer", "Fictional Officer", '["loan_officer"]'),
    )
    key(app_rt, "mortgage_originator_involvement", "INV-1", credit_request_id=CR)
    put(app_rt, "mortgage_originator_involvement", "INV-1", "originator_user_id", "fictional-officer")
    put(app_rt, "mortgage_originator_involvement", "INV-1", "nmlsr_identifier", "123456")
    put(
        app_rt,
        "mortgage_originator_involvement",
        "INV-1",
        "reporting_basis",
        {
            "acted_as_mlo": True,
            "identifier_source": "fictional source",
            "primary_responsibility": True,
            "source": "fictional source",
            "effective_from": "2027-01-01",
            "assessed_on": "2027-02-01",
        },
    )
    evidence = {
        "involvement_id": "INV-1",
        "officer_email": "officer@example.invalid",
        "officer_phone": "555-0100",
        "creditor_identifier_status": "not_assigned",
        "broker_present": False,
    }
    result = contact_information(app_rt, CR, evidence)
    assert result["officer_name"] == "Fictional Officer"
    assert result["officer_identifier"] == "123456"
    assert "creditor_identifier" not in result
    with pytest.raises(FactError, match="Contact Information.*involvement"):
        contact_information(app_rt, CR, {**evidence, "involvement_id": "unknown"})


@pytest.mark.spec("N-08")
def test_loan_estimate_contact_evidence_records_a_valid_request_involvement(app_rt):
    from los.operations.loan_estimate import EVIDENCE, record_loan_estimate_evidence
    from los.operations.registry import Call

    app_rt.conn.execute(
        "INSERT INTO app_user (user_id, display_name, roles) VALUES (?, ?, ?)",
        ("fictional-officer", "Fictional Officer", '["loan_officer"]'),
    )
    key(app_rt, "document", "DOC-CONTACT")
    key(app_rt, "mortgage_originator_involvement", "INV-1", credit_request_id=CR)
    put(app_rt, "mortgage_originator_involvement", "INV-1", "originator_user_id", "fictional-officer")
    put(app_rt, "mortgage_originator_involvement", "INV-1", "nmlsr_identifier", "123456")
    put(
        app_rt,
        "mortgage_originator_involvement",
        "INV-1",
        "reporting_basis",
        {
            "acted_as_mlo": True,
            "identifier_source": "fictional source",
            "primary_responsibility": True,
            "source": "fictional source",
            "effective_from": "2027-01-01",
            "assessed_on": "2027-02-01",
        },
    )
    contact = {
        "involvement_id": "INV-1",
        "officer_email": "officer@example.invalid",
        "officer_phone": "555-0100",
        "creditor_identifier_status": "not_assigned",
        "broker_present": False,
    }
    call = Call(
        app_rt,
        {"user_id": USER},
        {"application_id": APP, "credit_request_id": CR},
        body={"evidence_document_id": "DOC-CONTACT", "contact": contact},
    )
    event_id = record_loan_estimate_evidence(call)["event_id"]
    assert (
        next(event for event in events_of(app_rt, APP, EVIDENCE) if event.event_id == event_id).payload["contact"]
        == contact
    )


def prepare_loan_estimate_fixed_app(app_rt):
    from los.operations.loan_estimate import record_loan_estimate_evidence
    from los.operations.registry import Call
    from los.services import pricing

    for party in ("P1", "P2"):
        address = f"ADDR-{party}"
        key(app_rt, "address", address, party_id=party)
        for name, value in {
            "address_type": "mailing",
            "line1": "Example Road",
            "city": "Sampletown",
            "state": "ST",
            "postal_code": "00000",
        }.items():
            put(app_rt, "address", address, name, value)
    put(
        app_rt,
        "collateral",
        "COL1",
        "address",
        {"line": "Property Road", "city": "Sampletown", "state": "ST", "postal_code": "00000"},
    )
    put(app_rt, "credit_request", CR, "requested_amount", Decimal("1200"))
    put(app_rt, "credit_request", CR, "term_months", 24)
    put(app_rt, "credit_request", CR, "maturity_date", date(2029, 4, 1))
    put(app_rt, "pricing_terms", "PT1", "note_rate", Decimal("0"))
    calculation = {
        "source": "fictional schedule",
        "regular_monthly_timing": True,
        "prepaid_interest": "0",
        "fee_allocations": [],
        "specific_credits": [],
        "schedule": [{"principal": "50", "interest": "0", "mortgage_insurance": "0"} for _ in range(24)],
    }
    pricing.price(app_rt, CR, {"calculation_evidence": calculation}, by=USER)
    from los.calc.apr import apr

    computed_apr = apr(Decimal("1200"), [Decimal("50")] * 24)
    put(app_rt, "pricing_terms", "PT1", "apr", computed_apr)
    app_rt.conn.execute(
        "UPDATE determination SET superseded_at = ? WHERE rule_id = 'AR-07' AND subject_id = ?",
        (app_rt.clock.now().isoformat(), CR),
    )
    app_rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, evaluated_at) "
        "VALUES ('AR-07', '1', 'credit_request', ?, 'applies', ?, ?)",
        (CR, json.dumps({"appraisal_copies_required": True}), app_rt.clock.now().isoformat()),
    )
    app_rt.conn.execute(
        "INSERT INTO app_user (user_id, display_name, roles) VALUES (?, ?, ?)",
        ("fictional-officer", "Fictional Officer", '["loan_officer"]'),
    )
    key(app_rt, "mortgage_originator_involvement", "INV-1", credit_request_id=CR)
    put(app_rt, "mortgage_originator_involvement", "INV-1", "originator_user_id", "fictional-officer")
    put(app_rt, "mortgage_originator_involvement", "INV-1", "nmlsr_identifier", "123456")
    put(
        app_rt,
        "mortgage_originator_involvement",
        "INV-1",
        "reporting_basis",
        {
            "acted_as_mlo": True,
            "identifier_source": "fictional source",
            "primary_responsibility": True,
            "source": "fictional source",
            "effective_from": "2027-01-01",
            "assessed_on": "2027-01-01",
        },
    )
    key(app_rt, "document", "DOC-LE")
    body = {
        "evidence_document_id": "DOC-LE",
        "rate_locked": False,
        "escrow_required": False,
        "cost_offer_expires_at": at(2027, 3, 15),
        "purchase": {
            "assumed_loans": "0",
            "third_party_payments": "2000",
            "deposit": "100",
            "seller_credits": "0",
            "other_adjustments": "0",
            "specific_lender_credits": "0",
            "general_lender_credits": "0",
            "property_tax_monthly": "100.25",
            "insurance_monthly": "50.00",
            "assessments_monthly": "0",
            "tax_basis": "Post-closing assessed value",
            "insurance_basis": "Replacement cost",
            "all_required_settlement_costs_identified": True,
            "appraisal_applies": True,
            "signature_line": False,
            "homeowners_insurance_statement": False,
        },
        "transaction": {
            "purchases_property": True,
            "has_seller": True,
            "refinances_same_property": False,
            "new_construction": False,
            "sale_price": "2000",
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
            "involvement_id": "INV-1",
            "officer_email": "officer@example.invalid",
            "officer_phone": "555-0100",
            "creditor_identifier_status": "not_assigned",
            "broker_present": False,
        },
    }
    record_loan_estimate_evidence(
        Call(app_rt, {"user_id": USER}, {"application_id": APP, "credit_request_id": CR}, body=body)
    )
    return app_rt


@pytest.fixture
def loan_estimate_fixed_app(app_rt):
    return prepare_loan_estimate_fixed_app(app_rt)


@pytest.mark.spec("N-08")
def test_loan_estimate_assembler_joins_fixed_purchase_sources(loan_estimate_fixed_app):
    from los.notices.loan_estimate import assemble_components

    app_rt = loan_estimate_fixed_app
    result = assemble_components(app_rt, APP, CR)
    assert result["general"]["applicants"][0]["name"] == "Sample Party P1"
    assert result["terms"]["principal_and_interest"] == Decimal("50")
    assert result["supplemental"]["transaction"]["purpose"] == "Purchase"
    from los.notices.loan_estimate import loan_estimate_document

    document = loan_estimate_document(app_rt, APP, CR)
    assert document["cash_to_close"]["cash_to_close"] == Decimal("700")
    assert document["comparisons"]["principal_paid"] == Decimal("1200")
    assert document["projected_payment"]["total_monthly"] == Decimal("50")
    from los.notices import content
    from los.notices.render import render

    preview = render("N-08-LE", content.n08_le_data(app_rt, APP, CR))
    assert preview.text.startswith(
        "This document has the content of the Loan Estimate, not the page layout of the official form."
    )
    assert "Cash to Close: 700" in preview.text
    assert "Closing Costs Financed: 0" in preview.text
    assert "Seller Credits: 0" in preview.text
    assert "Property Road" in preview.text
    with pytest.raises(ControlError, match="written"):
        disclosures.send_loan_estimate(app_rt, APP, by=USER, method="oral", sent_at=at(2027, 3, 1))
    with pytest.raises(FactError, match="transaction evidence"):
        disclosures.send_loan_estimate(
            app_rt, APP, by=USER, method=METHOD, sent_at=datetime(2027, 3, 1, 8, 0, tzinfo=ZoneInfo(INSTITUTION_ZONE))
        )
    identifier = disclosures.send_loan_estimate(app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 3, 1))[0]
    row = app_rt.conn.execute(
        "SELECT content, data_snapshot FROM communication WHERE communication_id = ?", (identifier,)
    ).fetchone()
    snapshot = json.loads(row["data_snapshot"])
    assert "Date Issued: 2027-03-01" in row["content"]
    assert snapshot["request_id"] == CR
    assert snapshot["rate_lock_expiry"] == "no rate lock"
    assert "specific_lender_credits" not in snapshot
    assert "general_lender_credits" not in snapshot
    assert snapshot["cash_to_close"]["cash_to_close"] == "700.00"
    for item in (
        "Loan Term:",
        "Purpose:",
        "Product:",
        "Loan Type:",
        "Loan ID #:",
        "Rate Lock:",
        "Estimated closing costs expire:",
        "Loan Amount:",
        "Interest Rate:",
        "Monthly Principal & Interest:",
        "Prepayment Penalty:",
        "Balloon Payment:",
        "PROJECTED PAYMENTS",
        "Mortgage Insurance:",
        "Estimated Escrow:",
        "Estimated Total Monthly Payment:",
        "Estimated Taxes, Insurance & Assessments:",
        "Estimated Closing Costs:",
        "Estimated Cash to Close:",
        "Origination Charges:",
        "Points:",
        "Services You Cannot Shop For:",
        "Services You Can Shop For:",
        "Total Loan Costs:",
        "Recording Fees and Other Taxes:",
        "Transfer Taxes:",
        "Prepaid Interest:",
        "Property Taxes:",
        "Initial Escrow Payment at Closing:",
        "Other:",
        "Total Other Costs:",
        "Lender Credits:",
        "CALCULATING CASH TO CLOSE",
        "CONTACT INFORMATION",
        "In 5 Years:",
        "Principal Paid:",
        "Annual Percentage Rate:",
        "Total Interest Percentage:",
        "OTHER CONSIDERATIONS",
        "Assumption:",
        "Late Payment:",
        "Servicing:",
        "LOAN ACCEPTANCE",
        "www.consumerfinance.gov/mortgage-estimate",
    ):
        assert item in row["content"], item
    assert "adjustable_rate_table" in snapshot["not_applicable"]
    assert "adjustable_payment_table" in snapshot["not_applicable"]
    assert len(events_of(app_rt, APP, "EV-05")) == 1
    original = tuple(row)
    with pytest.raises(FactError, match="revision reason"):
        disclosures.send_loan_estimate(app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 3, 5))
    from los.workflow.events import record_event, register_event_type

    register_event_type("EV-06", "Intent to proceed")
    record_event(
        app_rt, APP, "EV-06", by=USER, occurred_at=at(2027, 3, 2), payload={"method": "in_person", "who": "P1"}
    )
    revised = disclosures.send_loan_estimate(
        app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 3, 5), revision_reason="Updated settlement information"
    )[0]
    saved = app_rt.conn.execute(
        "SELECT data_snapshot FROM communication WHERE communication_id = ?", (revised,)
    ).fetchone()
    revised_snapshot = json.loads(saved["data_snapshot"])
    assert "cost_offer_expires_at" not in revised_snapshot["general"]["rate_lock"]
    revision = revised_snapshot["revision"]
    assert revision == {"previous_communication_id": identifier, "reason": "Updated settlement information"}
    assert (
        tuple(
            app_rt.conn.execute(
                "SELECT content, data_snapshot FROM communication WHERE communication_id = ?", (identifier,)
            ).fetchone()
        )
        == original
    )
    assert len(events_of(app_rt, APP, "EV-05")) == 2
    assert not events_of(app_rt, APP, "tolerance_revision_evidence_recorded")


@pytest.mark.spec("N-08")
def test_loan_estimate_purchase_facts_require_exact_amounts_and_sources():
    from los.notices.loan_estimate import purchase_facts

    facts = {
        "assumed_loans": "0",
        "third_party_payments": "2000",
        "deposit": "100",
        "seller_credits": "0",
        "other_adjustments": "0",
        "specific_lender_credits": "0",
        "general_lender_credits": "0",
        "property_tax_monthly": "100.25",
        "insurance_monthly": "50.00",
        "assessments_monthly": "0",
        "tax_basis": "Post-closing assessed value",
        "insurance_basis": "Replacement cost",
        "all_required_settlement_costs_identified": True,
        "appraisal_applies": True,
        "signature_line": False,
        "homeowners_insurance_statement": False,
    }
    result = purchase_facts(facts)
    assert result["property_tax_monthly"] == Decimal("100.25")
    with pytest.raises(FactError, match="Cash to Close.*deposit"):
        purchase_facts({key: value for key, value in facts.items() if key != "deposit"})
    with pytest.raises(FactError, match="Cash to Close.*deposit"):
        purchase_facts({**facts, "deposit": 100.0})


@pytest.mark.spec("N-08")
def test_loan_estimate_arm_contract_separates_air_from_ap():
    from los.notices.loan_estimate import contract_information

    facts = {
        "principal_may_increase": False,
        "rate_may_increase": True,
        "payment_may_increase": True,
        "prepayment_penalty": False,
        "balloon_payment": False,
        "payment_changes_other_than_rate": False,
        "seasonal": False,
        "assumable": False,
        "late_days": 15,
        "late_charge": "5",
        "late_charge_unit": "percent",
        "servicing": "retain",
        "increase_details": {
            "first_rate_change_month": 13,
            "first_payment_change_month": 13,
            "maximum_rate_first_month": 13,
            "maximum_payment_first_month": 13,
        },
    }
    result = contract_information(facts)
    assert result["adjustable_payment_table"] is False
    assert result["adjustable_rate_table"] is True
    with pytest.raises(FactError, match="Loan Terms.*increase"):
        contract_information({key: value for key, value in facts.items() if key != "increase_details"})


@pytest.mark.spec("N-08")
def test_loan_estimate_refinance_evidence_requires_exact_payoffs():
    from los.notices.loan_estimate import refinance_facts

    facts = {
        "total_payoffs": "1000",
        "specific_lender_credits": "0",
        "general_lender_credits": "0",
        "property_tax_monthly": "100.25",
        "insurance_monthly": "50",
        "assessments_monthly": "0",
        "tax_basis": "Post-closing assessed value",
        "insurance_basis": "Replacement cost",
        "all_required_settlement_costs_identified": True,
        "appraisal_applies": True,
        "signature_line": False,
        "homeowners_insurance_statement": False,
    }
    assert refinance_facts(facts)["total_payoffs"] == Decimal("1000")
    with pytest.raises(FactError, match="Payoffs.*total_payoffs"):
        refinance_facts({key: value for key, value in facts.items() if key != "total_payoffs"})


@pytest.mark.spec("N-08")
def test_loan_estimate_arm_refinance_saves_air_and_alternative_cash(loan_estimate_fixed_app):
    from los.calc.apr import apr
    from los.operations.loan_estimate import record_loan_estimate_evidence
    from los.operations.registry import Call
    from los.services import pricing

    rt = loan_estimate_fixed_app
    second_year = [
        ("47.31", "6.00"),
        ("47.78", "5.53"),
        ("48.26", "5.05"),
        ("48.74", "4.57"),
        ("49.23", "4.08"),
        ("49.72", "3.59"),
        ("50.22", "3.09"),
        ("50.72", "2.59"),
        ("51.23", "2.08"),
        ("51.74", "1.57"),
        ("52.26", "1.05"),
        ("52.79", "0.53"),
    ]
    schedule = [{"principal": p, "interest": i, "mortgage_insurance": "0"} for p, i in [("50", "0")] * 12 + second_year]
    calculation = {
        "source": "fictional ARM schedule",
        "regular_monthly_timing": True,
        "prepaid_interest": "0",
        "fee_allocations": [],
        "specific_credits": [],
        "schedule": schedule,
        "rate_periods": [
            {"start_month": 1, "annual_rate": "0"},
            {
                "start_month": 13,
                "annual_rate": "12",
                "index": "9",
                "margin": "3",
                "periodic_cap": "12",
                "index_source": "fictional index",
                "index_verified": True,
            },
        ],
        "contract_bounds": {
            "source": "fictional note",
            "floor": "0",
            "lifetime_cap": "12",
            "periodic_cap": "12",
            "low_rates": ["0", "0"],
            "high_rates": ["0", "12"],
        },
    }
    pricing.price(
        rt,
        CR,
        {
            "rate_type": "adjustable",
            "index_name": "sofr",
            "margin": "3",
            "periodic_cap": "12",
            "lifetime_cap": "12",
            "floor": "0",
            "adjust_frequency": "annual",
            "calculation_evidence": calculation,
        },
        by=USER,
    )
    amount_list = [Decimal(row["principal"]) + Decimal(row["interest"]) for row in schedule]
    put(rt, "pricing_terms", "PT1", "apr", apr(Decimal("1200"), amount_list))
    rt.conn.execute(
        "UPDATE determination SET superseded_at = ? WHERE rule_id = 'AR-07' AND subject_id = ?",
        (rt.clock.now().isoformat(), CR),
    )
    rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, evaluated_at) "
        "VALUES ('AR-07', '1', 'credit_request', ?, 'applies', ?, ?)",
        (CR, json.dumps({"appraisal_copies_required": True}), rt.clock.now().isoformat()),
    )
    body = {
        "evidence_document_id": "DOC-LE",
        "transaction": {
            "purchases_property": False,
            "has_seller": False,
            "refinances_same_property": True,
            "new_construction": False,
            "property_value": "2000",
            "loan_type": "Conventional",
            "product_features": [],
            "future_rates_known": False,
            "initial_rate_known": True,
            "first_rate_change_month": 12,
            "adjustment_frequency_months": 12,
        },
        "contract": {
            "principal_may_increase": False,
            "rate_may_increase": True,
            "payment_may_increase": True,
            "prepayment_penalty": False,
            "balloon_payment": False,
            "payment_changes_other_than_rate": False,
            "seasonal": False,
            "assumable": False,
            "late_days": 15,
            "late_charge": "5",
            "late_charge_unit": "percent",
            "servicing": "retain",
            "increase_details": {
                "first_rate_change_month": 13,
                "first_payment_change_month": 13,
                "maximum_rate_first_month": 13,
                "maximum_payment_first_month": 13,
            },
        },
        "refinance": {
            "total_payoffs": "1000",
            "specific_lender_credits": "0",
            "general_lender_credits": "0",
            "property_tax_monthly": "100.25",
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
    record_loan_estimate_evidence(
        Call(rt, {"user_id": USER}, {"application_id": APP, "credit_request_id": CR}, body=body)
    )
    identifier = disclosures.send_loan_estimate(rt, APP, by=USER, method=METHOD, sent_at=at(2027, 3, 1))[0]
    row = rt.conn.execute(
        "SELECT content, data_snapshot FROM communication WHERE communication_id = ?", (identifier,)
    ).fetchone()
    snapshot = json.loads(row["data_snapshot"])
    assert snapshot["general"]["purpose"] == "Refinance"
    assert snapshot["cash_to_close"]["cash_to_close"] == "200.00"
    assert "to the borrower" in row["content"]
    assert "ADJUSTABLE INTEREST RATE" in row["content"]
    assert "ranges from 50 to 53" in row["content"]
    for item in (
        "Prop. Value:",
        "Index + Margin:",
        "Initial Interest Rate:",
        "Minimum/Maximum Interest Rate:",
        "First Change:",
        "Subsequent Changes:",
        "First Change Limit:",
        "Subsequent Change Limit:",
        "Total Payoffs and Payments:",
        "to the borrower",
    ):
        assert item in row["content"], item
    assert "adjustable_payment_table" in snapshot["not_applicable"]
    assert "adjustable_rate_table" not in snapshot["not_applicable"]
    assert snapshot["projected_payment"]["adjustable_ranges"][0]["low_exact"] != "50"
    assert "ADJUSTABLE PAYMENT" not in row["content"]
    assert "LIABILITY AFTER FORECLOSURE" in row["content"]
    assert len(events_of(rt, APP, "EV-05")) == 1


@pytest.mark.spec("N-08")
def test_loan_estimate_revision_does_not_assign_unscoped_intent_to_one_of_multiple_requests(loan_estimate_fixed_app):
    from los.workflow.events import record_event, register_event_type

    rt = loan_estimate_fixed_app
    disclosures.send_loan_estimate(rt, APP, by=USER, method=METHOD, credit_request_id=CR, sent_at=at(2027, 3, 1))
    key(rt, "credit_request", "CR2", application_id=APP)
    register_event_type("EV-06", "Intent to proceed")
    record_event(rt, APP, "EV-06", by=USER, occurred_at=at(2027, 3, 2), payload={"method": "in_person", "who": "P1"})
    identifier = disclosures.send_loan_estimate(
        rt,
        APP,
        by=USER,
        method=METHOD,
        credit_request_id=CR,
        sent_at=at(2027, 3, 5),
        revision_reason="Updated information",
    )[0]
    row = rt.conn.execute(
        "SELECT data_snapshot FROM communication WHERE communication_id = ?", (identifier,)
    ).fetchone()
    assert "cost_offer_expires_at" in json.loads(row["data_snapshot"])["general"]["rate_lock"]


@pytest.mark.spec("N-08")
def test_loan_estimate_fee_rows_keep_exact_tolerance_snapshot(loan_estimate_fixed_app):
    from los.services import pricing

    rt = loan_estimate_fixed_app
    key(rt, "fee", "F-LE", credit_request_id=CR)
    for name, value in {
        "fee_type": "appraisal",
        "amount": Decimal("100.49"),
        "paid_by": "applicant",
        "paid_to_category": "third_party",
        "disclosure_section": "f2",
        "finance_charge_evidence": {"cash_comparable_amount": "100.49", "prepaid": True},
        "tolerance_evidence": {
            "kind": "service",
            "service": "Appraisal",
            "required": True,
            "may_shop": False,
            "payee": "third_party",
            "bona_fide": True,
            "best_information": True,
            "estimate_basis": "fictional quote",
        },
    }.items():
        put(rt, "fee", "F-LE", name, value)
    rt.store.set("fee", "F-LE", "tolerance_bucket", "zero", source="system_derived", collected_by=USER)
    pricing.derive_fee_flags(rt, "F-LE", by=USER)
    evidence = rt.store.get("pricing_terms", "PT1", "calculation_evidence").value
    evidence["fee_allocations"] = [{"fee_id": "F-LE", "borrower_amount": "100.49", "financed": False, "prepaid": True}]
    pricing.price(rt, CR, {"calculation_evidence": evidence}, by=USER)
    rt.conn.execute(
        "UPDATE determination SET superseded_at = ? WHERE rule_id = 'AR-07' AND subject_id = ?",
        (rt.clock.now().isoformat(), CR),
    )
    rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, evaluated_at) "
        "VALUES ('AR-07', '1', 'credit_request', ?, 'applies', ?, ?)",
        (CR, json.dumps({"appraisal_copies_required": True}), rt.clock.now().isoformat()),
    )
    identifier = disclosures.send_loan_estimate(rt, APP, by=USER, method=METHOD, sent_at=at(2027, 3, 1))[0]
    row = rt.conn.execute(
        "SELECT content, data_snapshot FROM communication WHERE communication_id = ?", (identifier,)
    ).fetchone()
    snapshot = json.loads(row["data_snapshot"])
    assert snapshot["tolerance_charges"] == [{"fee_id": "F-LE", "amount": "100.49", "bucket": "zero"}]
    assert "Appraisal fee: 100" in row["content"]
    assert "Total Loan Costs: 100" in row["content"]
    assert snapshot["cash_to_close"]["cash_to_close"] == "800.49"
    assert "Cash to Close: 800" in row["content"]


@pytest.mark.spec("N-08")
def test_loan_estimate_origination_fee_requires_explicit_points_evidence(loan_estimate_fixed_app):
    from los.operations.loan_estimate import record_loan_estimate_evidence
    from los.operations.registry import Call
    from los.services import pricing

    rt = loan_estimate_fixed_app
    key(rt, "fee", "F-ORIG", credit_request_id=CR)
    for name, value in {
        "fee_type": "origination",
        "amount": Decimal("12.34"),
        "paid_by": "applicant",
        "paid_to_category": "creditor",
        "disclosure_section": "f1",
        "finance_charge_evidence": {"cash_comparable_amount": "12.34", "prepaid": True},
        "tolerance_evidence": {
            "kind": "origination",
            "bona_fide": True,
            "best_information": True,
            "estimate_basis": "fictional quote",
        },
    }.items():
        put(rt, "fee", "F-ORIG", name, value)
    rt.store.set("fee", "F-ORIG", "tolerance_bucket", "zero", source="system_derived", collected_by=USER)
    pricing.derive_fee_flags(rt, "F-ORIG", by=USER)
    evidence = rt.store.get("pricing_terms", "PT1", "calculation_evidence").value
    evidence["fee_allocations"] = [{"fee_id": "F-ORIG", "borrower_amount": "12.34", "financed": False, "prepaid": True}]
    pricing.price(rt, CR, {"calculation_evidence": evidence}, by=USER)
    rt.conn.execute(
        "UPDATE determination SET superseded_at = ? WHERE rule_id = 'AR-07' AND subject_id = ?",
        (rt.clock.now().isoformat(), CR),
    )
    rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, evaluated_at) "
        "VALUES ('AR-07', '1', 'credit_request', ?, 'applies', ?, ?)",
        (CR, json.dumps({"appraisal_copies_required": True}), rt.clock.now().isoformat()),
    )
    with pytest.raises(FactError, match="Origination Charges.*points"):
        disclosures.send_loan_estimate(rt, APP, by=USER, method=METHOD, sent_at=at(2027, 3, 1))
    points = {"evidence_document_id": "DOC-LE", "fee_details": [{"fee_id": "F-ORIG", "is_points": True}]}
    record_loan_estimate_evidence(
        Call(rt, {"user_id": USER}, {"application_id": APP, "credit_request_id": CR}, body=points)
    )
    with pytest.raises(FactError, match="points.*finance charge"):
        disclosures.send_loan_estimate(rt, APP, by=USER, method=METHOD, sent_at=at(2027, 3, 1))
    body = {"evidence_document_id": "DOC-LE", "fee_details": [{"fee_id": "F-ORIG", "is_points": False}]}
    record_loan_estimate_evidence(
        Call(rt, {"user_id": USER}, {"application_id": APP, "credit_request_id": CR}, body=body)
    )
    identifier = disclosures.send_loan_estimate(rt, APP, by=USER, method=METHOD, sent_at=at(2027, 3, 1))[0]
    row = rt.conn.execute(
        "SELECT content, data_snapshot FROM communication WHERE communication_id = ?", (identifier,)
    ).fetchone()
    assert "Origination fee: 12" in row["content"]
    assert json.loads(row["data_snapshot"])["tolerance_charges"][0]["amount"] == "12.34"


@pytest.mark.spec("N-08")
def test_loan_estimate_send_rejects_expired_offer_and_lock_independently(loan_estimate_fixed_app):
    from los.operations.loan_estimate import record_loan_estimate_evidence
    from los.operations.registry import Call

    rt = loan_estimate_fixed_app
    path = {"application_id": APP, "credit_request_id": CR}
    body = {"evidence_document_id": "DOC-LE", "rate_locked": False, "cost_offer_expires_at": at(2027, 2, 28)}
    record_loan_estimate_evidence(Call(rt, {"user_id": USER}, path, body=body))
    with pytest.raises(FactError, match="closing cost offer.*expired"):
        disclosures.send_loan_estimate(rt, APP, by=USER, method=METHOD, sent_at=at(2027, 3, 1))
    body.update(
        {"rate_locked": True, "rate_lock_expires_at": at(2027, 2, 28), "cost_offer_expires_at": at(2027, 3, 15)}
    )
    record_loan_estimate_evidence(Call(rt, {"user_id": USER}, path, body=body))
    with pytest.raises(FactError, match="rate lock.*expired"):
        disclosures.send_loan_estimate(rt, APP, by=USER, method=METHOD, sent_at=at(2027, 3, 1))


@pytest.mark.spec("N-08")
def test_loan_estimate_discloses_aggregate_lender_credits_with_exact_supported_components(loan_estimate_fixed_app):
    from los.operations.loan_estimate import record_loan_estimate_evidence
    from los.operations.registry import Call
    from los.services import pricing

    rt = loan_estimate_fixed_app
    key(rt, "fee", "F-CREDIT", credit_request_id=CR)
    for name, value in {
        "fee_type": "appraisal",
        "amount": Decimal("200.99"),
        "paid_by": "applicant",
        "paid_to_category": "third_party",
        "disclosure_section": "f2",
        "finance_charge_evidence": {"cash_comparable_amount": "200.99", "prepaid": True},
        "tolerance_evidence": {
            "kind": "service",
            "service": "Appraisal",
            "required": True,
            "may_shop": False,
            "payee": "third_party",
            "bona_fide": True,
            "best_information": True,
            "estimate_basis": "fictional quote",
        },
    }.items():
        put(rt, "fee", "F-CREDIT", name, value)
    rt.store.set("fee", "F-CREDIT", "tolerance_bucket", "zero", source="system_derived", collected_by=USER)
    pricing.derive_fee_flags(rt, "F-CREDIT", by=USER)
    source = rt.store.get("pricing_terms", "PT1", "calculation_evidence").value
    source["fee_allocations"] = [
        {"fee_id": "F-CREDIT", "borrower_amount": "200.99", "financed": False, "prepaid": True}
    ]
    source["specific_credits"] = [{"id": "fictional-credit", "target_fee_id": "F-CREDIT", "amount": "100.49"}]
    pricing.price(rt, CR, {"calculation_evidence": source}, by=USER)
    rt.conn.execute(
        "UPDATE determination SET superseded_at = ? WHERE rule_id = 'AR-07' AND subject_id = ?",
        (rt.clock.now().isoformat(), CR),
    )
    rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, evaluated_at) "
        "VALUES ('AR-07', '1', 'credit_request', ?, 'applies', ?, ?)",
        (CR, json.dumps({"appraisal_copies_required": True}), rt.clock.now().isoformat()),
    )
    original = next(
        e for e in events_of(rt, APP, "loan_estimate_supplemental_evidence_recorded") if "purchase" in e.payload
    )
    purchase = dict(original.payload["purchase"])
    purchase.update({"specific_lender_credits": "100.49", "general_lender_credits": "50.49"})
    record_loan_estimate_evidence(
        Call(
            rt,
            {"user_id": USER},
            {"application_id": APP, "credit_request_id": CR},
            body={"evidence_document_id": "DOC-LE", "purchase": purchase},
        )
    )
    rt.clock.set(at(2027, 3, 1))
    identifier = disclosures.send_loan_estimate(rt, APP, by=USER, method=METHOD, sent_at=at(2027, 3, 1))[0]
    row = rt.conn.execute(
        "SELECT content, data_snapshot FROM communication WHERE communication_id = ?", (identifier,)
    ).fetchone()
    snapshot = json.loads(row["data_snapshot"])
    assert snapshot["specific_lender_credits"] == "100.49"
    assert snapshot["general_lender_credits"] == "50.49"
    assert "Lender Credits: -151" in row["content"]
    assert "Lender Credits of -151" in row["content"]
    assert "Specific lender credits:" not in row["content"]
    assert snapshot["cash_to_close"]["cash_to_close"] == "750.01"
    assert "Cash to Close: 750" in row["content"]
    assert snapshot["comparisons"]["in_five_years"] == "1401"
    from los.services.tolerance import preview
    from los.services.trid_completion import record_tolerance_evidence

    rt.clock.set(at(2027, 3, 2))
    record_tolerance_evidence(
        rt,
        APP,
        {
            "credit_request_id": CR,
            "evidence_document_id": "DOC-LE",
            "charges": [{"fee_id": "F-CREDIT", "amount": "200.99", "obtained": True}],
            "estimated_specific_credits": "100.49",
            "estimated_general_credits": "50.49",
            "actual_specific_credits": "100.49",
            "actual_general_credits": "50.49",
            "prior_refund": "0",
            "settlement_final": True,
        },
        by=USER,
    )
    assert preview(rt, APP, CR).refund == Decimal("0")
    purchase["general_lender_credits"] = "40.49"
    record_loan_estimate_evidence(
        Call(
            rt,
            {"user_id": USER},
            {"application_id": APP, "credit_request_id": CR},
            body={"evidence_document_id": "DOC-LE", "purchase": purchase},
        )
    )
    disclosures.send_loan_estimate(
        rt, APP, by=USER, method=METHOD, sent_at=at(2027, 3, 2), revision_reason="Updated credit offer"
    )
    assert preview(rt, APP, CR) is None
    purchase["specific_lender_credits"] = "100.48"
    record_loan_estimate_evidence(
        Call(
            rt,
            {"user_id": USER},
            {"application_id": APP, "credit_request_id": CR},
            body={"evidence_document_id": "DOC-LE", "purchase": purchase},
        )
    )
    from los.notices import content

    with pytest.raises(FactError, match="Lender Credits.*allocations"):
        content.n08_le_data(rt, APP, CR)
    purchase.update({"specific_lender_credits": "100.49", "general_lender_credits": "1e1000"})
    record_loan_estimate_evidence(
        Call(
            rt,
            {"user_id": USER},
            {"application_id": APP, "credit_request_id": CR},
            body={"evidence_document_id": "DOC-LE", "purchase": purchase},
        )
    )
    with pytest.raises(FactError, match="Lender Credits.*cents"):
        content.n08_le_data(rt, APP, CR)

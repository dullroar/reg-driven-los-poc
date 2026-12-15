"""The condition deadlines and the waiver of the waiting period (DL-03, DL-17, DL-24 to DL-30, DL-33, DL-34, DL-R3)."""

import json
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

import los.deadlines.conditions  # noqa: F401  (registers the functions)
import los.services.pricing  # noqa: F401  (registers the APOR reference loader)
from los.clock import INSTITUTION_ZONE
from los.deadlines.conditions import condition_state, record_waiting_period_waiver
from los.deadlines.engine import deadlines_of
from los.errors import ControlError
from los.workflow.events import record_event

APP = "APP1"
CR = "CR1"
LINK = "CL1"
NOW = "2027-01-01T00:00:00+00:00"


def at(year: int, month: int, day: int, hour: int = 10) -> datetime:
    return datetime(year, month, day, hour, 0, tzinfo=ZoneInfo(INSTITUTION_ZONE))


def determine(rt, rule_id, entity, subject_id, outcome, **details):
    rt.conn.execute(
        "UPDATE determination SET superseded_at = ? WHERE rule_id = ? AND subject_id = ? AND superseded_at IS NULL",
        (NOW, rule_id, subject_id),
    )
    rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, evaluated_at)"
        " VALUES (?, '1', ?, ?, ?, ?, ?)",
        (rule_id, entity, subject_id, outcome, json.dumps(details), NOW),
    )


@pytest.fixture
def app_rt(rt):
    rt.conn.execute("INSERT INTO application (id, created_at, created_by) VALUES (?, ?, 'u1')", (APP, NOW))
    return rt


def rows(rt, rule_id):
    return [d for d in deadlines_of(rt, APP) if d.deadline_rule_id == rule_id]


def changed(rt):
    return record_event(rt, APP, "determinations_changed", by="u1")


def add_link(rt):
    rt.conn.execute("INSERT INTO collateral (id, created_at, created_by) VALUES ('COL1', ?, 'u1')", (NOW,))
    rt.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES (?, ?, ?, 'u1')",
        (CR, APP, NOW),
    )
    rt.conn.execute(
        "INSERT INTO collateral_link (id, credit_request_id, collateral_id, created_at, created_by)"
        " VALUES (?, ?, 'COL1', ?, 'u1')",
        (LINK, CR, NOW),
    )


# -- rows that the engine reads from `applies_when` -----------------------------------------------------------


@pytest.mark.spec("DL-03")
def test_dl03_row_and_stop_event(app_rt):
    determine(app_rt, "AR-04", "application", APP, "covered")
    record_event(app_rt, APP, "EV-03", by="u1", occurred_at=at(2027, 3, 1))
    (row,) = rows(app_rt, "DL-03")
    assert (row.status, row.due_at) == ("open", date(2027, 3, 4))
    assert condition_state(app_rt, APP, "DL-03") == "open"
    record_event(app_rt, APP, "settlement_provider_list_sent", by="u1", occurred_at=at(2027, 3, 4))
    assert rows(app_rt, "DL-03")[0].status == "met"
    assert condition_state(app_rt, APP, "DL-03") == "met"


@pytest.mark.spec("DL-03")
def test_dl03_no_row_when_not_covered(app_rt):
    determine(app_rt, "AR-04", "application", APP, "not_covered")
    record_event(app_rt, APP, "EV-03", by="u1", occurred_at=at(2027, 3, 1))
    assert rows(app_rt, "DL-03") == []
    assert condition_state(app_rt, APP, "DL-03") == "not_applicable"


@pytest.mark.spec("DL-17")
def test_dl17_escrow_required(app_rt, establish_escrow):
    app_rt.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES (?, ?, ?, 'u1')", (CR, APP, NOW)
    )
    determine(app_rt, "AR-05", "credit_request", CR, "hpml", escrow_required=True)
    changed(app_rt)
    assert len(rows(app_rt, "DL-17")) == 1
    assert condition_state(app_rt, APP, "DL-17") == "open"
    establish_escrow(app_rt, APP, CR, "u1")
    assert rows(app_rt, "DL-17")[0].status == "met"
    assert condition_state(app_rt, APP, "DL-17") == "met"


@pytest.mark.spec("DL-17")
def test_dl17_no_row_without_escrow(app_rt):
    app_rt.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES (?, ?, ?, 'u1')", (CR, APP, NOW)
    )
    determine(app_rt, "AR-05", "credit_request", CR, "not_hpml", escrow_required=False)
    changed(app_rt)
    assert rows(app_rt, "DL-17") == []
    assert condition_state(app_rt, APP, "DL-17") == "not_applicable"


@pytest.mark.spec("DL-24")
def test_dl24_eir_disclosure(app_rt):
    app_rt.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES (?, ?, ?, 'u1')", (CR, APP, NOW)
    )
    determine(app_rt, "AR-09", "credit_request", CR, "required")
    changed(app_rt)
    assert len(rows(app_rt, "DL-24")) == 1
    record_event(app_rt, APP, "notice_sent:N-04", by="u1")
    assert rows(app_rt, "DL-24")[0].status == "met"
    assert condition_state(app_rt, APP, "DL-24") == "met"


@pytest.mark.spec("DL-24")
def test_dl24_not_required(app_rt):
    app_rt.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES (?, ?, ?, 'u1')", (CR, APP, NOW)
    )
    determine(app_rt, "AR-09", "credit_request", CR, "not_required")
    changed(app_rt)
    assert rows(app_rt, "DL-24") == []
    assert condition_state(app_rt, APP, "DL-24") == "not_applicable"


@pytest.mark.spec("DL-30")
@pytest.mark.parametrize("outcome", ["notice_required", "score_disclosure_exception"])
def test_dl30_bare_send_event_is_not_evidence(app_rt, outcome):
    app_rt.conn.execute("INSERT INTO party (id, created_at, created_by) VALUES ('P1', ?, 'u1')", (NOW,))
    app_rt.conn.execute(
        "INSERT INTO application_party (id, application_id, party_id, created_at, created_by)"
        " VALUES ('AP1', ?, 'P1', ?, 'u1')",
        (APP, NOW),
    )
    app_rt.store.set("party", "P1", "party_kind", "individual", source="seed", collected_by="u1", change_reason="test")
    app_rt.store.set(
        "application_party", "AP1", "role", "applicant", source="seed", collected_by="u1", change_reason="test"
    )
    app_rt.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES (?, ?, ?, 'u1')", (CR, APP, NOW)
    )
    determine(app_rt, "AR-18", "credit_request", CR, outcome)
    changed(app_rt)
    ids = {d.deadline_rule_id for d in deadlines_of(app_rt, APP)}
    assert ids & {"DL-30", "DL-30 score"} == {"DL-30" if outcome == "notice_required" else "DL-30 score"}
    assert condition_state(app_rt, APP, "DL-30") == "open"
    record_event(app_rt, APP, "risk_based_pricing_notice_sent", by="u1")
    assert condition_state(app_rt, APP, "DL-30") == "open"
    record_event(app_rt, APP, "EV-11", by="u1", payload={"decision": "approve"})
    assert condition_state(app_rt, APP, "DL-30") == "open"
    record_event(app_rt, APP, "risk_based_pricing_notice_sent", by="u1")
    assert condition_state(app_rt, APP, "DL-30") == "open"


@pytest.mark.spec("DL-30")
def test_dl30_not_applicable(app_rt):
    app_rt.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES (?, ?, ?, 'u1')", (CR, APP, NOW)
    )
    determine(app_rt, "AR-18", "credit_request", CR, "not_applicable")
    changed(app_rt)
    assert rows(app_rt, "DL-30") == [] and rows(app_rt, "DL-30 score") == []
    assert condition_state(app_rt, APP, "DL-30") == "not_applicable"


@pytest.mark.spec("DL-34")
def test_dl34_always_before_commitment(app_rt):
    record_event(app_rt, APP, "EV-01", by="u1")
    assert len(rows(app_rt, "DL-34")) == 1
    assert condition_state(app_rt, APP, "DL-34") == "open"
    record_event(app_rt, APP, "lending_limit_checked", by="u1")
    assert rows(app_rt, "DL-34")[0].status == "met"
    assert condition_state(app_rt, APP, "DL-34") == "met"


# -- function rows --------------------------------------------------------------------------------------------


@pytest.mark.spec("DL-25")
def test_dl25_follows_the_parameter(app_rt):
    changed(app_rt)  # offers_differential_rates is true in the reference data
    assert len(rows(app_rt, "DL-25")) == 1
    assert condition_state(app_rt, APP, "DL-25") == "open"
    record_event(app_rt, APP, "notice_sent:N-05", by="u1")
    assert rows(app_rt, "DL-25")[0].status == "met"
    assert condition_state(app_rt, APP, "DL-25") == "met"


@pytest.mark.spec("DL-25")
def test_dl25_not_applicable_when_one_rate(app_rt):
    app_rt.conn.execute("UPDATE parameter SET value = 'false' WHERE parameter = 'offers_differential_rates'")
    changed(app_rt)
    assert rows(app_rt, "DL-25") == []
    assert condition_state(app_rt, APP, "DL-25") == "not_applicable"


@pytest.mark.spec("DL-26")
def test_dl26_structure_is_collateral(app_rt):
    add_link(app_rt)
    determine(app_rt, "AR-16", "collateral_link", LINK, "not_in_sfha")
    changed(app_rt)
    assert len(rows(app_rt, "DL-26")) == 1
    assert condition_state(app_rt, APP, "DL-26") == "open"
    record_event(app_rt, APP, "flood_determination_completed", by="u1")
    assert rows(app_rt, "DL-26")[0].status == "met"
    assert condition_state(app_rt, APP, "DL-26") == "met"


@pytest.mark.spec("DL-26")
def test_dl26_no_structure(app_rt):
    add_link(app_rt)
    determine(app_rt, "AR-16", "collateral_link", LINK, "no_structure")
    changed(app_rt)
    assert rows(app_rt, "DL-26") == []
    assert condition_state(app_rt, APP, "DL-26") == "not_applicable"


@pytest.mark.spec("DL-27")
def test_dl27_notice_and_date(app_rt):
    add_link(app_rt)
    determine(app_rt, "AR-16", "collateral_link", LINK, "designated_loan", notice_required=True)
    record_event(app_rt, APP, "determinations_changed", by="u1", payload={"expected_closing_date": "2027-06-30"})
    (row,) = rows(app_rt, "DL-27")
    assert row.due_at == date(2027, 6, 20)  # flood_notice_lead_days is 10
    record_event(app_rt, APP, "notice_received:N-06", by="u1")
    assert rows(app_rt, "DL-27")[0].status == "met"
    assert condition_state(app_rt, APP, "DL-27") == "met"


@pytest.mark.spec("DL-27")
def test_dl27_no_date_without_closing_date_and_no_row_without_notice(app_rt):
    add_link(app_rt)
    determine(app_rt, "AR-16", "collateral_link", LINK, "designated_loan", notice_required=True)
    changed(app_rt)
    assert rows(app_rt, "DL-27")[0].due_at is None
    determine(app_rt, "AR-16", "collateral_link", LINK, "not_in_sfha", notice_required=False)
    assert condition_state(app_rt, APP, "DL-27") == "not_applicable"


@pytest.mark.spec("DL-26")
def test_a_new_determination_trigger_does_not_reopen_a_met_condition(app_rt):
    add_link(app_rt)
    determine(app_rt, "AR-16", "collateral_link", LINK, "designated_loan")
    changed(app_rt)
    done = record_event(app_rt, APP, "flood_determination_completed", by="u1")
    changed(app_rt)
    assert {row.satisfied_by_event_id for row in rows(app_rt, "DL-26")} == {done.event_id}


@pytest.mark.spec("DL-28")
def test_dl28_designated_loan(app_rt):
    add_link(app_rt)
    determine(app_rt, "AR-16", "collateral_link", LINK, "designated_loan")
    changed(app_rt)
    assert len(rows(app_rt, "DL-28")) == 1
    record_event(app_rt, APP, "flood_insurance_in_force", by="u1")
    assert rows(app_rt, "DL-28")[0].status == "met"
    assert condition_state(app_rt, APP, "DL-28") == "met"


@pytest.mark.spec("DL-28")
def test_dl28_not_designated(app_rt):
    add_link(app_rt)
    determine(app_rt, "AR-16", "collateral_link", LINK, "not_in_sfha")
    changed(app_rt)
    assert rows(app_rt, "DL-28") == []
    assert condition_state(app_rt, APP, "DL-28") == "not_applicable"


@pytest.mark.spec("DL-29")
def test_dl29_flood_escrow_notice(app_rt):
    add_link(app_rt)
    app_rt.conn.execute("INSERT INTO party (id, created_at, created_by) VALUES ('P1', ?, 'u1')", (NOW,))
    app_rt.conn.execute(
        "INSERT INTO application_party (id, application_id, party_id, created_at, created_by)"
        " VALUES ('AP1', ?, 'P1', ?, 'u1')",
        (APP, NOW),
    )
    app_rt.conn.execute(
        "INSERT INTO flood_determination (id, collateral_id, created_at, created_by) VALUES ('FD1', 'COL1', ?, 'u1')",
        (NOW,),
    )
    for entity, entity_id, attribute, value in (
        ("collateral", "COL1", "address", {"line": "1 Example Road"}),
        ("flood_determination", "FD1", "in_sfha", "Y"),
        ("flood_determination", "FD1", "community_participates", "Y"),
        ("flood_determination", "FD1", "flood_zone", "ae"),
    ):
        app_rt.store.set(entity, entity_id, attribute, value, source="seed", collected_by="u1")
    determine(
        app_rt, "AR-16", "collateral_link", LINK, "designated_loan", escrow_required=True, escrow_notice_required=True
    )
    changed(app_rt)
    assert len(rows(app_rt, "DL-29")) == 1
    record_event(app_rt, APP, "notice_sent:N-07", by="u1")
    assert rows(app_rt, "DL-29")[0].status == "open"
    from los.services.disclosures import send_flood_escrow_notice

    send_flood_escrow_notice(app_rt, APP, by="u1", method="us_mail", credit_request_id=CR)
    assert rows(app_rt, "DL-29")[0].status == "met"
    assert condition_state(app_rt, APP, "DL-29") == "met"


@pytest.mark.spec("DL-29")
def test_dl29_no_escrow(app_rt):
    add_link(app_rt)
    determine(
        app_rt, "AR-16", "collateral_link", LINK, "designated_loan", escrow_required=False, escrow_notice_required=False
    )
    changed(app_rt)
    assert rows(app_rt, "DL-29") == []
    assert condition_state(app_rt, APP, "DL-29") == "not_applicable"


@pytest.mark.spec("DL-33")
def test_dl33_outside_territory(app_rt):
    determine(app_rt, "AR-12", "application", APP, "notice_required")
    changed(app_rt)
    assert len(rows(app_rt, "DL-33")) == 1
    record_event(app_rt, APP, "territory_requirement_met", by="u1")
    assert rows(app_rt, "DL-33")[0].status == "met"
    assert condition_state(app_rt, APP, "DL-33") == "met"


@pytest.mark.spec("DL-33")
def test_dl33_in_territory(app_rt):
    determine(app_rt, "AR-12", "application", APP, "in_territory")
    changed(app_rt)
    assert rows(app_rt, "DL-33") == []
    assert condition_state(app_rt, APP, "DL-33") == "not_applicable"


def test_condition_state_refuses_an_unknown_rule(app_rt):
    from los.errors import FactError

    with pytest.raises(FactError):
        condition_state(app_rt, APP, "DL-01")


# -- DL-R3 ----------------------------------------------------------------------------------------------------


def add_party(rt, party_id, liability, kind="individual"):
    rt.conn.execute("INSERT INTO party (id, created_at, created_by) VALUES (?, ?, 'u1')", (party_id, NOW))
    link = f"AP-{party_id}"
    rt.conn.execute(
        "INSERT INTO application_party (id, application_id, party_id, created_at, created_by)"
        " VALUES (?, ?, ?, ?, 'u1')",
        (link, APP, party_id, NOW),
    )
    for entity, entity_id, attribute, value in (
        ("application_party", link, "liability", liability),
        ("party", party_id, "party_kind", kind),
    ):
        add_fact(rt, entity, entity_id, attribute, value)


def add_fact(rt, entity, entity_id, attribute, value):
    rt.conn.execute(
        "INSERT INTO fact (entity, entity_id, attribute, value, source, collected_at, collected_by,"
        " verification_status) VALUES (?, ?, ?, ?, 'seed', ?, 'u1', 'unverified')",
        (entity, entity_id, attribute, value, NOW),
    )


def add_document(rt, document_id, document_type):
    rt.conn.execute("INSERT INTO document (id, created_at, created_by) VALUES (?, ?, 'u1')", (document_id, NOW))
    add_fact(rt, "document", document_id, "document_type", document_type)


@pytest.fixture
def waiver_rt(app_rt):
    determine(app_rt, "AR-04", "application", APP, "covered")
    add_party(app_rt, "P1", "primary")
    add_party(app_rt, "P2", "primary")
    add_party(app_rt, "P3", "secondary")
    add_document(app_rt, "D1", "other")
    add_document(app_rt, "D2", "preprinted_waiver_form")
    record_event(app_rt, APP, "EV-05", by="u1", occurred_at=at(2027, 3, 4))
    record_event(app_rt, APP, "EV-14", by="u1", occurred_at=at(2027, 3, 9))
    return app_rt


def waive(rt, **changes):
    arguments = {
        "by": "u1",
        "statement_document_id": "D1",
        "signed_by_party_ids": ["P1", "P2"],
        "emergency_description": "The house was damaged by a flood and the closing cannot wait.",
    }
    arguments.update(changes)
    return record_waiting_period_waiver(rt, APP, **arguments)


@pytest.mark.spec("DL-R3")
def test_waiver_valid(waiver_rt):
    assert {d.status for d in rows(waiver_rt, "DL-02") + rows(waiver_rt, "DL-05")} == {"open"}
    event = waive(waiver_rt)
    assert event.payload["signed_by_party_ids"] == ["P1", "P2"]
    assert {d.status for d in rows(waiver_rt, "DL-02") + rows(waiver_rt, "DL-05")} == {"waived"}
    assert len(rows(waiver_rt, "DL-02")) == 1 and len(rows(waiver_rt, "DL-05")) == 1


@pytest.mark.spec("DL-R3")
def test_waiver_refused_when_a_primary_consumer_did_not_sign(waiver_rt):
    with pytest.raises(ControlError):
        waive(waiver_rt, signed_by_party_ids=["P1"])
    assert {d.status for d in rows(waiver_rt, "DL-02")} == {"open"}


@pytest.mark.spec("DL-R3")
def test_waiver_refused_for_an_empty_description(waiver_rt):
    with pytest.raises(ControlError):
        waive(waiver_rt, emergency_description="   ")


@pytest.mark.spec("DL-R3")
def test_waiver_refused_for_a_preprinted_form(waiver_rt):
    with pytest.raises(ControlError):
        waive(waiver_rt, statement_document_id="D2")
    assert {d.status for d in rows(waiver_rt, "DL-05")} == {"open"}


@pytest.mark.spec("DL-17")
def test_escrow_bare_establishment_event_is_not_account_evidence(app_rt):
    app_rt.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES (?, ?, ?, 'u1')", (CR, APP, NOW)
    )
    determine(app_rt, "AR-05", "credit_request", CR, "hpml", escrow_required=True)
    changed(app_rt)
    record_event(app_rt, APP, "escrow_account_established", by="u1")
    assert condition_state(app_rt, APP, "DL-17") == "open"
    from los.workflow.gates import check

    blockers = check(app_rt, "G-05", APP).blockers
    assert sum(blocker.code == "DL-17_NOT_MET" for blocker in blockers) == 1


@pytest.mark.spec("DL-17", "132")
def test_escrow_establishment_uses_request_scoped_sourced_analysis(app_rt):
    from los.operations.escrow import establish
    from los.operations.registry import Call

    app_rt.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES (?, ?, ?, 'u1')", (CR, APP, NOW)
    )
    app_rt.conn.execute("INSERT INTO document (id, created_at, created_by) VALUES ('escrow-doc', ?, 'u1')", (NOW,))
    determine(app_rt, "AR-05", "credit_request", CR, "hpml", escrow_required=True)
    changed(app_rt)
    call = Call(
        app_rt,
        {"user_id": "u1"},
        path={"application_id": APP, "credit_request_id": CR},
        body={
            "established_at": app_rt.clock.now(),
            "analysis_at": app_rt.clock.now() - timedelta(seconds=1),
            "analysis_document_id": "escrow-doc",
            "account_document_id": "escrow-doc",
            "first_payment_date": date(2027, 4, 1),
            "charges": [
                {
                    "kind": "tax",
                    "amount": "1200",
                    "disbursement_date": "2028-02-01",
                    "source": "tax bill",
                    "deadlines_reviewed": True,
                    "document_id": "escrow-doc",
                }
            ],
            "loan_condition": True,
            "mortgage_payment": "1000",
        },
    )
    result = establish(call)
    assert result["initial_deposit"] == "300"
    assert condition_state(app_rt, APP, "DL-17") == "met"


@pytest.mark.spec("DL-17", "G-05")
def test_escrow_sibling_and_later_establishment_cannot_cover_request(app_rt, establish_escrow):
    from datetime import timedelta

    from los.deadlines.engine import _rules, stop_events

    for request in (CR, "CR2"):
        app_rt.conn.execute(
            "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES (?, ?, ?, 'u1')",
            (request, APP, NOW),
        )
        determine(app_rt, "AR-05", "credit_request", request, "hpml", escrow_required=True)
    changed(app_rt)
    first = app_rt.clock.now()
    establish_escrow(app_rt, APP, CR, "u1")
    assert condition_state(app_rt, APP, "DL-17") == "open"
    app_rt.clock.set(first + timedelta(days=1))
    establish_escrow(app_rt, APP, "CR2", "u1")
    rule = next(rule for rule in _rules(app_rt) if rule.spec_id == "DL-17")
    assert stop_events(app_rt, APP, rule, as_of=first) == []
    from los.workflow.gates import check

    blocked = check(app_rt, "G-05", APP, consummation_date=first.date(), consummation_at=first)
    assert sum(blocker.code == "DL-17_NOT_MET" for blocker in blocked.blockers) == 1
    assert condition_state(app_rt, APP, "DL-17") == "met"


def test_escrow_rejects_conflict_with_recorded_first_payment(app_rt, establish_escrow):
    from datetime import timedelta

    app_rt.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES (?, ?, ?, 'u1')", (CR, APP, NOW)
    )
    app_rt.store.set(
        "credit_request",
        CR,
        "first_payment_date",
        app_rt.clock.today() + timedelta(days=60),
        source="seed",
        collected_by="u1",
    )
    from los.errors import FactError

    with pytest.raises(FactError, match="first payment"):
        establish_escrow(app_rt, APP, CR, "u1")


def test_escrow_reconciles_recorded_principal_interest_and_escrow(app_rt, establish_escrow):
    from datetime import timedelta
    from decimal import Decimal

    from los.errors import FactError
    from los.workflow.terms import record_terms

    app_rt.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES (?, ?, ?, 'u1')", (CR, APP, NOW)
    )
    first = app_rt.clock.today() + timedelta(days=30)
    record_terms(
        app_rt,
        CR,
        "approved",
        {
            "amount": "100000",
            "rate": "5",
            "maturity_date": first.replace(year=2057),
            "first_payment_date": first,
            "accrual_basis": "30/360",
            "payment_frequency": "monthly",
            "payment_amount": "900",
        },
        by="u1",
    )
    with pytest.raises(FactError, match="payment"):
        establish_escrow(app_rt, APP, CR, "u1")
    account = establish_escrow(app_rt, APP, CR, "u1", payment_basis="principal_interest", other_monthly=Decimal("0"))
    assert account.payload["payment_basis"] == "principal_interest"


def test_escrow_rejects_disbursement_after_recorded_deadline(app_rt):
    from los.errors import FactError
    from los.operations.escrow import establish
    from los.operations.registry import Call

    app_rt.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES (?, ?, ?, 'u1')", (CR, APP, NOW)
    )
    app_rt.conn.execute("INSERT INTO document (id, created_at, created_by) VALUES ('escrow-doc', ?, 'u1')", (NOW,))
    call = Call(
        app_rt,
        {"user_id": "u1"},
        path={"application_id": APP, "credit_request_id": CR},
        body={
            "established_at": app_rt.clock.now(),
            "analysis_at": app_rt.clock.now() - timedelta(seconds=1),
            "analysis_document_id": "escrow-doc",
            "account_document_id": "escrow-doc",
            "first_payment_date": date(2027, 4, 1),
            "charges": [
                {
                    "kind": "tax",
                    "amount": "1200",
                    "disbursement_date": "2027-12-01",
                    "source": "tax bill",
                    "document_id": "escrow-doc",
                    "deadlines_reviewed": True,
                    "penalty_deadline": "2027-11-30",
                }
            ],
            "loan_condition": True,
            "mortgage_payment": "1000",
        },
    )
    with pytest.raises(FactError, match="deadline"):
        establish(call)


def test_escrow_analysis_must_precede_establishment(app_rt):
    from datetime import timedelta

    from los.errors import FactError
    from los.operations.escrow import establish
    from los.operations.registry import Call

    app_rt.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES (?, ?, ?, 'u1')", (CR, APP, NOW)
    )
    app_rt.conn.execute("INSERT INTO document (id, created_at, created_by) VALUES ('escrow-doc', ?, 'u1')", (NOW,))
    now = app_rt.clock.now()
    call = Call(
        app_rt,
        {"user_id": "u1"},
        path={"application_id": APP, "credit_request_id": CR},
        body={
            "established_at": now - timedelta(days=2),
            "analysis_at": now - timedelta(days=1),
            "analysis_document_id": "escrow-doc",
            "account_document_id": "escrow-doc",
            "first_payment_date": date(2027, 4, 1),
            "charges": [
                {
                    "kind": "tax",
                    "amount": "1200",
                    "disbursement_date": "2027-12-01",
                    "source": "tax bill",
                    "document_id": "escrow-doc",
                    "deadlines_reviewed": True,
                }
            ],
            "loan_condition": True,
            "mortgage_payment": "1000",
        },
    )
    with pytest.raises(FactError, match="analysis"):
        establish(call)


@pytest.mark.spec("DL-17", "G-05", "AR-05")
def test_escrow_real_small_creditor_exemption_applies(seeded_rt):
    from los.rules.determinations import current
    from los.rules.engine import run_rules
    from los.services.pricing import price

    app, request = "s01-app-1", "s01-cr-1"
    # Isolated legacy replay: OI-02 predates the matched prospective decision.
    seeded_rt.conn.execute("DELETE FROM rdd_binding")
    run_rules(seeded_rt, app)
    assert current(seeded_rt.conn, "AR-03", request).outcome == "covered", current(seeded_rt.conn, "AR-03", request)
    price(seeded_rt, request, {"note_rate": "10.000", "rate_type": "fixed", "rate_set_date": date(2027, 3, 1)}, by="u1")
    run_rules(seeded_rt, app)
    determination = current(seeded_rt.conn, "AR-05", request)
    assert determination.outcome == "hpml", (determination.missing_facts, determination.rationale)
    assert determination.details["escrow_exemption"] == "small_creditor"
    assert determination.details["escrow_required"] is False
    assert condition_state(seeded_rt, app, "DL-17") == "not_applicable"
    from los.workflow.gates import check

    assert "DL-17_NOT_MET" not in {blocker.code for blocker in check(seeded_rt, "G-05", app).blockers}


@pytest.mark.spec("DL-17", "G-05", "AR-05")
def test_matched_march_small_creditor_needs_independent_exemption(seeded_rt):
    from los.rules.determinations import current
    from los.rules.engine import run_rules
    from los.services.pricing import price

    app, request = "s01-app-1", "s01-cr-1"
    seeded_rt.store.set(
        "credit_request",
        request,
        "expected_closing_date",
        date(2027, 3, 3),
        source="staff_observed",
        collected_by="u1",
        change_reason="Synthetic expected closing",
    )
    run_rules(seeded_rt, app)
    price(seeded_rt, request, {"note_rate": "10.000", "rate_type": "fixed", "rate_set_date": date(2027, 3, 1)}, by="u1")
    run_rules(seeded_rt, app)
    determination = current(seeded_rt.conn, "AR-05", request)
    assert determination.outcome == "hpml"
    assert determination.details["escrow_required"] is True, (determination.details, determination.missing_facts)
    assert determination.details["escrow_exemption"] == ""
    assert condition_state(seeded_rt, app, "DL-17") == "open"


@pytest.mark.spec("DL-25", "DT-1")
def test_dl25_missing_rate_policy_holds_the_closing_condition(app_rt):
    from los.deadlines.conditions import condition_status

    app_rt.conn.execute("DELETE FROM parameter WHERE parameter = 'offers_differential_rates'")
    changed(app_rt)
    assert condition_status(app_rt, APP, "DL-25").state == "not_determined"
    assert condition_state(app_rt, APP, "DL-25") == "open"


@pytest.mark.spec("DL-25", "N-05")
def test_dl25_ignores_a_recorded_oral_send_until_a_written_send(app_rt):
    changed(app_rt)
    record_event(app_rt, APP, "notice_sent:N-05", by="u1", payload={"method": "oral"})
    assert condition_state(app_rt, APP, "DL-25") == "open"
    assert rows(app_rt, "DL-25")[0].status == "open"
    record_event(app_rt, APP, "notice_sent:N-05", by="u1", payload={"method": "us_mail"})
    assert condition_state(app_rt, APP, "DL-25") == "met"
    assert rows(app_rt, "DL-25")[0].status == "met"


@pytest.mark.spec("DL-25", "N-05")
def test_dl25_reopens_saved_oral_completion_before_closing(app_rt):
    from los.deadlines.engine import sync

    changed(app_rt)
    oral = record_event(app_rt, APP, "notice_sent:N-05", by="u1", payload={"method": "oral"})
    app_rt.conn.execute(
        "UPDATE deadline SET status = 'met', satisfied_by_event_id = ? "
        "WHERE application_id = ? AND deadline_rule_id = 'DL-25'",
        (oral.event_id, APP),
    )
    sync(app_rt, APP)
    assert rows(app_rt, "DL-25")[0].status == "open"
    record_event(app_rt, APP, "notice_sent:N-05", by="u1", payload={"method": "us_mail"})
    assert rows(app_rt, "DL-25")[0].status == "met"


@pytest.mark.spec("DL-25", "N-05")
def test_dl25_retains_saved_terminal_oral_completion_after_closing(app_rt):
    from los.deadlines.engine import sync

    changed(app_rt)
    oral = record_event(app_rt, APP, "notice_sent:N-05", by="u1", payload={"method": "oral"})
    app_rt.conn.execute(
        "UPDATE deadline SET status = 'met', satisfied_by_event_id = ? "
        "WHERE application_id = ? AND deadline_rule_id = 'DL-25'",
        (oral.event_id, APP),
    )
    record_event(app_rt, APP, "EV-16", by="u1")
    sync(app_rt, APP)
    assert rows(app_rt, "DL-25")[0].status == "met"

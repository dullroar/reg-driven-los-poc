"""Tests of the work lists of a user by role (finding F-15 of plan role-pilot)."""

from datetime import date, datetime, timedelta
from decimal import Decimal

import pytest

from los.reports import regimes, worklists
from los.services import underwriting
from los.workflow.events import record_event
from los.workflow.tasks import open_task

PARTY = "PARTY1"
APPRAISER_PARTY = "APPRAISER1"


def _row(rt, table, row_id, **parents):
    names = ["id", *parents, "created_at", "created_by"]
    values = [row_id, *parents.values(), rt.clock.now().isoformat(), "setup"]
    rt.conn.execute(f"INSERT INTO {table} ({', '.join(names)}) VALUES ({', '.join('?' * len(names))})", values)


def _set(rt, entity, entity_id, **values):
    for name, value in values.items():
        rt.store.set(entity, entity_id, name, value, source="system_derived", collected_by="setup")


def _application(rt, application_id, status, amount="1000.00", **facts):
    """One application with one credit request and the status."""
    _row(rt, "application", application_id)
    _set(rt, "application", application_id, status=status, application_number=f"N-{application_id}", **facts)
    _set(rt, "application", application_id, notice_recipient_party_id=PARTY)
    _row(rt, "credit_request", f"{application_id}-cr", application_id=application_id)
    _set(rt, "credit_request", f"{application_id}-cr", requested_amount=Decimal(amount))


def _deadline(rt, application_id, rule_id, due_at=None, status="open"):
    event = record_event(rt, application_id, "state_changed", by="setup", payload={})
    rt.conn.execute(
        "INSERT INTO deadline (application_id, deadline_rule_id, trigger_event_id, subject_id, due_at, status,"
        " class, note, created_at) VALUES (?, ?, ?, ?, ?, ?, 'M', '', ?)",
        (application_id, rule_id, event.event_id, application_id, due_at, status, rt.clock.now().isoformat()),
    )


@pytest.fixture
def base(rt):
    _row(rt, "party", PARTY)
    _set(rt, "party", PARTY, legal_name="Rowan Meadowbrook")
    return rt


def user(role, user_id="u1", party_id=None):
    return {"user_id": user_id, "roles": [role], "party_id": party_id}


def section(rt, who):
    found = worklists.work_lists(rt, who)
    assert len(found) == 1
    return found[0]


def ids(found):
    return [row["application_id"] for row in found["rows"]]


def test_each_section_has_a_title_a_sentence_columns_and_rows(base):
    _application(base, "A1", "underwriting", assigned_officer_user_id="u1")
    found = section(base, user("loan_officer"))
    assert found["title"] == "My open applications"
    assert found["description"].endswith(".")
    keys = [column["key"] for column in found["columns"]]
    assert keys[:4] == ["application_number", "principal_applicant", "status", "worst_mark"]
    assert all(column["label"] for column in found["columns"])
    row = found["rows"][0]
    assert set(keys) <= set(row)
    assert row["application_id"] == "A1"
    assert row["application_number"] == "N-A1"
    assert row["principal_applicant"] == "Rowan Meadowbrook"
    assert row["status"] == "underwriting"
    assert row["worst_mark"] in regimes.MARKS


def test_the_loan_officer_gets_own_open_applications_with_deadline_and_tasks(base):
    _application(base, "A1", "received", assigned_officer_user_id="u1")
    _application(base, "A2", "withdrawn", assigned_officer_user_id="u1")
    _application(base, "A3", "received", assigned_officer_user_id="other")
    _application(base, "A4", "received", assigned_csr_user_id="u1")
    _deadline(base, "A1", "DL-08", "2027-03-20")
    _deadline(base, "A1", "DL-09", "2027-03-10")
    _deadline(base, "A1", "DL-02", "2027-03-02")  # a waiting date is not a deadline to meet
    open_task(base, "A1", "check", "Check the file")
    found = section(base, user("loan_officer"))
    assert ids(found) == ["A1"]
    row = found["rows"][0]
    assert row["next_deadline"]["deadline_rule_id"] == "DL-09"
    assert row["next_deadline"]["due_at"] == date(2027, 3, 10)
    assert row["next_deadline"]["title"]
    assert row["open_tasks"] == 1


def test_the_representative_gets_the_applications_that_wait(base):
    mine = {"assigned_csr_user_id": "u1"}
    _application(base, "A1", "incomplete", **mine)
    _application(base, "A2", "received", **mine)
    open_task(base, "A2", "check", "Check the file")
    _application(base, "A3", "received", **mine)
    _deadline(base, "A3", "DL-13", "2027-03-04")
    _application(base, "A4", "received", **mine)  # nothing waits
    _deadline(base, "A4", "DL-34")  # a deadline that no notice meets
    _deadline(base, "A4", "DL-13", "2027-03-04", status="met")
    _application(base, "A5", "withdrawn", **mine)
    open_task(base, "A5", "check", "Check the file")
    _application(base, "A6", "incomplete", assigned_csr_user_id="other")
    found = section(base, user("customer_service_rep"))
    assert found["title"] == "Applications that wait for data or a notice"
    assert ids(found) == ["A1", "A2", "A3"]
    first, second, third = found["rows"]
    assert (first["missing_items"], second["missing_items"]) == (True, False)
    assert second["open_tasks"] == 1
    assert [item["deadline_rule_id"] for item in third["notices_due"]] == ["DL-13"]


def test_the_credit_analyst_gets_complete_and_underwriting_with_the_days(base):
    completed = base.clock.now() - timedelta(days=5)
    _application(base, "A1", "complete", amount="2500.00", completed_at=completed)
    _application(base, "A2", "underwriting")
    _application(base, "A3", "received")
    _application(base, "A4", "approved")
    found = section(base, user("underwriter"))
    assert found["title"] == "Applications to analyse"
    assert ids(found) == ["A1", "A2"]
    assert found["rows"][0]["requested_amount"] == Decimal("2500.00")
    assert found["rows"][0]["days_since_complete"] == 5
    assert found["rows"][1]["days_since_complete"] is None


def test_the_days_count_in_the_zone_of_the_institution(base):
    # 03:00 UTC on 2027-03-01 is 2027-02-28 in the institution zone.
    _application(base, "A1", "underwriting", completed_at=datetime.fromisoformat("2027-03-01T03:00:00+00:00"))
    assert section(base, user("underwriter"))["rows"][0]["days_since_complete"] == 1


def test_the_approver_gets_underwriting_with_a_recommendation_or_an_exception(base):
    unmet = [{"standard": "repayment", "measured": "1.0", "threshold": "1.2", "met": False}]
    _application(base, "A1", "underwriting")
    underwriting.record_standards(base, "A1", unmet, by="u-uw1")
    _application(base, "A2", "underwriting")
    underwriting.record_standards(base, "A2", unmet, by="u-uw1")
    underwriting.add_exception(base, "A2", standard="repayment", compensating_factors="Cash reserve", by="u-uw1")
    _application(base, "A3", "underwriting")  # the analyst recorded nothing
    _application(base, "A4", "approved")
    underwriting.record_standards(base, "A4", unmet, by="u-uw1")
    found = section(base, user("approver"))
    assert found["title"] == "Decisions that wait for an approver"
    assert ids(found) == ["A1", "A2"]
    assert [row["exceptions"] for row in found["rows"]] == [0, 1]


def _valuation(rt, valuation_id, collateral_id, **facts):
    _row(rt, "valuation", valuation_id, collateral_id=collateral_id)
    _set(rt, "valuation", valuation_id, **facts)


def test_the_appraiser_gets_the_open_orders_with_the_property_and_no_credit_data(base):
    _row(base, "party", APPRAISER_PARTY)
    _application(base, "A1", "underwriting")
    _row(base, "collateral", "COL1")
    address = {"line1": "2 Prairie Road", "city": "Ames", "state": "IA", "postal_code": "50010"}
    _set(base, "collateral", "COL1", collateral_type="dwelling_1_4", address=address)
    _row(base, "collateral_link", "CL1", credit_request_id="A1-cr", collateral_id="COL1")
    _valuation(base, "V1", "COL1", evaluator_party_id=APPRAISER_PARTY)
    _valuation(base, "V2", "COL1", evaluator_party_id=APPRAISER_PARTY, completed_at=base.clock.now())
    _valuation(base, "V3", "COL1", evaluator_party_id=PARTY)
    found = section(base, user("appraiser", party_id=APPRAISER_PARTY))
    assert found["title"] == "Valuations to complete"
    assert [row["valuation_id"] for row in found["rows"]] == ["V1"]
    row = found["rows"][0]
    assert row["application_id"] == "A1"
    assert row["collateral"] not in (None, "", "Collateral", "dwelling_1_4")  # the label of the type
    assert row["property_address"] == "2 Prairie Road, Ames, IA 50010"
    # No amount of the credit, no status of the decision and no compliance mark.
    assert set(row) == {
        "application_id",
        "application_number",
        "principal_applicant",
        "valuation_id",
        "collateral_id",
        "collateral",
        "property_address",
    }
    assert section(base, user("appraiser"))["rows"] == []  # a user with no evaluator party has no order


def _loan(rt, application_id, booked=False):
    loan_id = f"{application_id}-loan"
    _row(rt, "loan", loan_id, credit_request_id=f"{application_id}-cr")
    if booked:
        _set(rt, "loan", loan_id, booked_at=rt.clock.now())
    return loan_id


def test_the_closer_gets_the_closing_states_and_the_loans_to_book(base):
    _application(base, "A1", "closing_prep")
    _application(base, "A2", "consummated")
    _loan(base, "A2")
    _application(base, "A3", "funded")
    _loan(base, "A3")
    _application(base, "A4", "booked")
    _loan(base, "A4", booked=True)
    _application(base, "A5", "underwriting")
    found = section(base, user("closer"))
    assert found["title"] == "Applications to close and loans to book"
    assert ids(found) == ["A1", "A2", "A3"]
    assert [row["loans_not_booked"] for row in found["rows"]] == [0, 1, 1]


def _disbursement(rt, disbursement_id, loan_id, **facts):
    _row(rt, "disbursement", disbursement_id, loan_id=loan_id)
    _set(rt, "disbursement", disbursement_id, amount=Decimal("500.00"), payee="Seed Co", **facts)


def test_each_funding_role_gets_the_disbursements_that_wait_for_it(base):
    _application(base, "A1", "consummated")
    _loan(base, "A1")  # no disbursement yet
    _application(base, "A2", "consummated")
    _disbursement(base, "D2", _loan(base, "A2"), authorized_by="u-fauth", payee_verification="call")
    _application(base, "A3", "consummated")
    _disbursement(base, "D3", _loan(base, "A3"), authorized_by="u-fauth")  # the payee is not verified
    _application(base, "A4", "funded")
    _disbursement(
        base, "D4", _loan(base, "A4"), authorized_by="u-fauth", released_by="u-frel", payee_verification="call"
    )
    authorizer = section(base, user("funding_authorizer"))
    assert authorizer["title"] == "Disbursements that wait for authorization"
    assert [(row["application_id"], row["disbursement_id"]) for row in authorizer["rows"]] == [
        ("A1", None),
        ("A3", "D3"),
    ]
    releaser = section(base, user("funding_releaser"))
    assert releaser["title"] == "Disbursements that wait for release"
    assert [(row["application_id"], row["disbursement_id"]) for row in releaser["rows"]] == [
        ("A2", "D2"),
        ("A3", "D3"),
    ]
    assert releaser["rows"][0]["amount"] == Decimal("500.00")


@pytest.mark.parametrize("role", ["compliance", "examiner"])
def test_compliance_and_the_examiner_get_the_applications_with_a_problem(base, monkeypatch, role):
    for application_id in ("A1", "A2", "A3"):
        _application(base, application_id, "underwriting")
    marks = {
        "A1": {"ecoa": regimes.ATTENTION, "flood": regimes.OUT_OF_COMPLIANCE, "hmda": regimes.IN_COMPLIANCE},
        "A2": {"ecoa": regimes.IN_COMPLIANCE, "flood": regimes.NOT_APPLICABLE},
        "A3": {"ecoa": regimes.ATTENTION},
    }
    monkeypatch.setattr(
        regimes,
        "regime_statuses",
        lambda rt, application_id, known=None: [
            regimes.RegimeStatus(regime_id, mark, ()) for regime_id, mark in marks[application_id].items()
        ],
    )
    found = section(base, user(role))
    assert found["title"] == 'Applications with a mark "Out of compliance" or "Attention"'
    assert ids(found) == ["A1", "A3"]
    first = found["rows"][0]
    assert first["worst_mark"] == regimes.OUT_OF_COMPLIANCE
    assert [(item["regime_id"], item["mark"]) for item in first["regimes"]] == [
        ("ecoa", regimes.ATTENTION),
        ("flood", regimes.OUT_OF_COMPLIANCE),
    ]
    assert all(item["label"] for item in first["regimes"])


def test_the_administrator_has_no_section(base):
    assert worklists.work_lists(base, user("administrator")) == []


def test_a_user_with_more_roles_gets_each_section_once(base):
    who = {"user_id": "u1", "roles": ["examiner", "compliance", "loan_officer"], "party_id": None}
    assert [item["section_id"] for item in worklists.work_lists(base, who)] == ["officer", "compliance"]


def test_the_work_lists_write_nothing(base):
    _application(base, "A1", "underwriting", assigned_officer_user_id="u1")
    before = base.conn.total_changes
    worklists.work_lists(base, {"user_id": "u1", "roles": ["loan_officer", "compliance"], "party_id": None})
    assert base.conn.total_changes == before

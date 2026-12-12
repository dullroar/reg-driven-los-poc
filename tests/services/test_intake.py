"""Intake services: first contact to underwriting (requirements 001 and 059, DL-08, DL-09)."""

from datetime import date

import pytest

from los.deadlines.engine import deadlines_of, sync
from los.errors import FactError, WorkflowError
from los.services import intake
from los.workflow.events import events_of, record_event
from los.workflow.states import status_of

USER = "u1"
PURPOSE = {"use_of_proceeds": "purchase_dwelling", "purpose_class": "personal_family_household"}


def rows(rt, app, rule_id):
    return [d for d in deadlines_of(rt, app) if d.deadline_rule_id == rule_id]


def set_regime_a(rt, app):
    rt.conn.execute(
        "UPDATE determination SET superseded_at = ? WHERE rule_id = 'AR-06' AND subject_id = ?",
        (rt.clock.now().isoformat(), app),
    )
    rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, evaluated_at)"
        " VALUES ('AR-06', '1', 'application', ?, 'regime_a', ?)",
        (app, rt.clock.now().isoformat()),
    )


def new_application(rt):
    return intake.create_application(rt, by=USER, channel="in_person")


@pytest.mark.spec("001")
def test_create_application_holds_no_applicant_data(rt):
    app = new_application(rt)
    assert len(app) == 32
    int(app, 16)  # a new_id: hexadecimal, no meaning
    assert status_of(rt, app) == "received"
    assert [e.event_type for e in events_of(rt, app, "EV-01")] == ["EV-01"]
    facts = rt.store.current("application", app)
    assert set(facts) == {"application_number", "channel", "received_at", "status"}


@pytest.mark.spec("001")
def test_each_application_gets_the_next_number_of_the_year(rt):
    year = rt.clock.today().year
    made = [new_application(rt) for _ in range(3)]
    numbers = [rt.store.get("application", app, "application_number") for app in made]
    assert [fact.value for fact in numbers] == [f"A-{year}-{n:04d}" for n in (1, 2, 3)]
    assert {fact.source for fact in numbers} == {"system_derived"}


@pytest.mark.spec("001")
def test_an_application_with_no_number_gets_one_once(rt):
    year = rt.clock.today().year
    for app in ("app-b", "app-a"):
        rt.conn.execute(
            "INSERT INTO application (id, created_at, created_by) VALUES (?, ?, 'seed')",
            (app, rt.clock.now().isoformat()),
        )
    intake.number_applications(rt.conn, rt.store)
    intake.number_applications(rt.conn, rt.store)
    found = [rt.store.history("application", app, "application_number") for app in ("app-a", "app-b")]
    assert [[fact.value for fact in versions] for versions in found] == [[f"A-{year}-0001"], [f"A-{year}-0002"]]


@pytest.mark.spec("028")
@pytest.mark.parametrize(
    ("roles", "attribute"),
    [
        ('["loan_officer"]', "assigned_officer_user_id"),
        ('["customer_service_rep"]', "assigned_csr_user_id"),
        ('["customer_service_rep", "loan_officer"]', "assigned_officer_user_id"),
    ],
)
def test_the_user_who_takes_an_application_is_assigned_by_role(rt, roles, attribute):
    rt.conn.execute(
        "INSERT OR REPLACE INTO app_user (user_id, display_name, roles) VALUES (?, 'Example User', ?)", (USER, roles)
    )
    facts = rt.store.current("application", new_application(rt))
    assert {name: fact.value for name, fact in facts.items() if name.startswith("assigned_")} == {attribute: USER}


@pytest.mark.spec("001")
def test_two_applications_have_different_ids(rt):
    assert new_application(rt) != new_application(rt)


@pytest.mark.spec("059")
def test_full_path_to_underwriting_with_deadlines(rt):
    app = new_application(rt)
    (dl09,) = rows(rt, app, "DL-09")
    assert dl09.status == "open"
    link = intake.add_party(
        rt, app, {"party_kind": "individual", "legal_name": "Example Person"}, "applicant", "primary", True, by=USER
    )
    assert rt.store.get("application_party", link.link_id, "role").value == "applicant"
    request = intake.add_credit_request(
        rt, app, {"requested_amount": "100000.00"}, [PURPOSE | {"amount": "100000.00"}], by=USER
    )
    collateral_id, link_id = intake.add_collateral(
        rt, request, {"collateral_type": "dwelling_1_4"}, {"lien_position": 1}, by=USER
    )
    assert rt.store.get("collateral_link", link_id, "lien_position").value == 1
    assert collateral_id
    intake.record_intent_to_proceed(rt, app, by=USER, method="phone", who="applicant")
    assert len(events_of(rt, app, "EV-06")) == 1

    event = intake.mark_complete(rt, app, by=USER)
    assert event.event_type == "EV-04"
    assert status_of(rt, app) == "underwriting"
    assert rt.store.get("application", app, "completed_at").value == event.occurred_at
    (dl09,) = rows(rt, app, "DL-09")
    assert dl09.status == "met"

    set_regime_a(rt, app)
    sync(rt, app)
    (dl08,) = rows(rt, app, "DL-08")
    assert dl08.status == "open"
    record_event(rt, app, "EV-10", by=USER)
    assert rows(rt, app, "DL-08")[0].status == "open"
    record_event(rt, app, "EV-11", by=USER)
    (dl08,) = rows(rt, app, "DL-08")
    assert dl08.status == "met"


def add_minimum(rt, app):
    intake.add_party(
        rt, app, {"party_kind": "individual", "legal_name": "Example Person"}, "applicant", "primary", True, by=USER
    )
    intake.add_credit_request(rt, app, {"requested_amount": "100.00"}, [PURPOSE | {"amount": "100.00"}], by=USER)


def test_incomplete_and_back(rt):
    app = new_application(rt)
    intake.mark_incomplete(rt, app, ["tax return"], by=USER)
    assert status_of(rt, app) == "incomplete"
    add_minimum(rt, app)
    intake.items_supplied(rt, app, by=USER, items=["tax return"])
    assert status_of(rt, app) == "received"
    intake.mark_complete(rt, app, by=USER)
    assert status_of(rt, app) == "underwriting"


def test_mark_incomplete_needs_items(rt):
    app = new_application(rt)
    with pytest.raises(FactError):
        intake.mark_incomplete(rt, app, [], by=USER)


def test_mark_complete_twice_is_refused_and_changes_nothing(rt):
    app = new_application(rt)
    add_minimum(rt, app)
    intake.mark_complete(rt, app, by=USER)
    with pytest.raises(WorkflowError):
        intake.mark_complete(rt, app, by=USER)
    assert len(events_of(rt, app, "EV-04")) == 1


def test_purpose_sum_must_equal_requested_amount(rt):
    app = new_application(rt)
    with pytest.raises(FactError, match="purpose_allocation.amount"):
        intake.add_credit_request(
            rt, app, {"requested_amount": "100000.00"}, [PURPOSE | {"amount": "90000.00"}], by=USER
        )
    assert rt.conn.execute("SELECT count(*) FROM credit_request").fetchone()[0] == 0
    assert events_of(rt, app, "EV-02") == []


def test_purpose_sum_with_two_purposes(rt):
    app = new_application(rt)
    other = {"use_of_proceeds": "closing_costs", "purpose_class": "personal_family_household"}
    request = intake.add_credit_request(
        rt,
        app,
        {"requested_amount": "100000.00"},
        [PURPOSE | {"amount": "97000.00"}, other | {"amount": "3000.00"}],
        by=USER,
    )
    assert (
        rt.conn.execute("SELECT count(*) FROM purpose_allocation WHERE credit_request_id = ?", (request,)).fetchone()[0]
        == 2
    )


def test_add_known_party_to_second_application(rt):
    first = new_application(rt)
    link = intake.add_party(rt, first, {"party_kind": "individual"}, "applicant", "primary", True, by=USER)
    second = new_application(rt)
    again = intake.add_party(rt, second, link.party_id, "co_applicant", "primary", True, by=USER)
    assert again.party_id == link.party_id
    with pytest.raises(FactError):
        intake.add_party(rt, second, "nobody", "applicant", "primary", True, by=USER)


def test_withdraw(rt):
    app = new_application(rt)
    event = intake.withdraw(rt, app, by=USER)
    assert event.event_type == "EV-12"
    assert status_of(rt, app) == "withdrawn"
    assert rt.store.get("application", app, "action_taken").value == "withdrawn"
    assert rt.store.get("application", app, "action_taken_date").value == date(2027, 3, 1)
    with pytest.raises(WorkflowError):
        intake.withdraw(rt, app, by=USER)


@pytest.mark.spec("059")
@pytest.mark.parametrize("party,has_request", [(False, False), (True, False), (False, True)])
def test_complete_refuses_missing_intake_without_writes(rt, party, has_request):
    app = new_application(rt)
    if party:
        intake.add_party(
            rt, app, {"party_kind": "individual", "legal_name": "Example Person"}, "applicant", "primary", True, by=USER
        )
    if has_request:
        intake.add_credit_request(rt, app, {"requested_amount": "100.00"}, [PURPOSE | {"amount": "100.00"}], by=USER)
    before = {
        table: list(rt.conn.execute(f"SELECT * FROM {table} ORDER BY rowid")) for table in ("fact", "event", "deadline")
    }
    with pytest.raises(WorkflowError) as error:
        intake.mark_complete(rt, app, by=USER)
    assert ("a linked party" in str(error.value)) == (not party)
    assert ("a credit request" in str(error.value)) == (not has_request)
    assert status_of(rt, app) == "received"
    assert before == {table: list(rt.conn.execute(f"SELECT * FROM {table} ORDER BY rowid")) for table in before}

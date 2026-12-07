"""The facts service: one transaction, field errors, TRID elements (requirement 056)."""

from datetime import date

import pytest

from los.errors import FactError
from los.operations.registry import call_operation
from los.services import intake
from los.services.facts import application_of, create_row, fact_history, record_facts
from los.workflow.events import events_of

USER = "u1"
PURPOSE = {"use_of_proceeds": "purchase_dwelling", "purpose_class": "personal_family_household", "amount": "50000.00"}


@pytest.mark.spec("056")
def test_non_applicant_facts_do_not_start_trid_elements(rt):
    app = intake.create_application(rt, by=USER, channel="online")
    link = intake.add_party(rt, app, {"legal_name": "Sample Organization"}, "seller", "none", False, by=USER)
    record_facts(rt, "party", link.party_id, {"gross_revenue_prior_fy": "45000.00"}, by=USER, source="document")
    assert not events_of(rt, app, "EV-02")
    intake.add_party(rt, app, link.party_id, "co_applicant", "primary", True, by=USER)
    assert {event.payload["element"] for event in events_of(rt, app, "EV-02")} == {"name", "income"}


def test_error_names_the_field_and_keeps_nothing(rt):
    app = intake.create_application(rt, by=USER, channel="online")
    party = intake.add_party(rt, app, {}, "applicant", "primary", True, by=USER).party_id
    with pytest.raises(FactError, match="party.party_kind"):
        record_facts(
            rt,
            "party",
            party,
            {"legal_name": "Example Person", "party_kind": "robot"},
            by=USER,
            source="applicant_stated",
        )
    assert rt.store.get("party", party, "legal_name") is None
    assert events_of(rt, app, "EV-02") == []


@pytest.mark.spec("056")
def test_six_trid_elements_give_ev03_once(rt):
    app = intake.create_application(rt, by=USER, channel="online")
    party = intake.add_party(rt, app, {}, "applicant", "primary", True, by=USER).party_id
    record_facts(
        rt,
        "party",
        party,
        {"legal_name": "Example Person", "tax_id": "000-00-0000"},
        by=USER,
        source="applicant_stated",
    )
    record_facts(rt, "party", party, {"gross_revenue_prior_fy": "60000.00"}, by=USER, source="applicant_stated")
    assert events_of(rt, app, "EV-03") == []
    request = intake.add_credit_request(rt, app, {"requested_amount": "50000.00"}, [PURPOSE], by=USER)
    collateral, _ = intake.add_collateral(
        rt, request, {"address": {"line1": "1 Example Road"}}, {"lien_position": 1}, by=USER
    )
    assert events_of(rt, app, "EV-03") == []
    valuation = create_row(rt, "valuation", by=USER, parents={"collateral_id": collateral})
    record_facts(rt, "valuation", valuation, {"value": "80000.00"}, by=USER, source="applicant_stated")
    assert len(events_of(rt, app, "EV-03")) == 1
    assert {e.payload["element"] for e in events_of(rt, app, "EV-02")} == {
        "name",
        "ssn",
        "income",
        "property_address",
        "estimated_value",
        "loan_amount",
    }
    assert rt.store.get("application", app, "trid_application_at") is not None
    # A second name or a changed value does not add an element or a second EV-03.
    record_facts(
        rt,
        "party",
        party,
        {"legal_name": "Other Name"},
        by=USER,
        source="applicant_stated",
        change_reason="Correction.",
    )
    assert len(events_of(rt, app, "EV-02")) == 6
    assert len(events_of(rt, app, "EV-03")) == 1


def test_application_of_and_history(rt):
    app = intake.create_application(rt, by=USER, channel="online")
    party = intake.add_party(rt, app, {}, "applicant", "primary", True, by=USER).party_id
    request = intake.add_credit_request(rt, app, {"requested_amount": "50000.00"}, [PURPOSE], by=USER)
    collateral, _ = intake.add_collateral(
        rt, request, {"collateral_type": "dwelling_1_4"}, {"lien_position": 1}, by=USER
    )
    assert application_of(rt, "party", party) == [app]
    assert application_of(rt, "credit_request", request) == [app]
    assert application_of(rt, "collateral", collateral) == [app]
    record_facts(
        rt,
        "credit_request",
        request,
        {"requested_amount": "60000.00"},
        by=USER,
        source="applicant_stated",
        change_reason="Raised.",
    )
    history = fact_history(rt, "credit_request", request, "requested_amount")
    assert [str(f.value) for f in history] == ["50000.00", "60000.00"]
    assert history[0].superseded_at is not None


def test_create_row_checks_parent_keys(rt):
    with pytest.raises(FactError):
        create_row(rt, "credit_request", by=USER, parents={})
    with pytest.raises(FactError):
        create_row(rt, "nothing", by=USER)


def _fact_count(rt):
    return rt.conn.execute("SELECT COUNT(*) FROM fact").fetchone()[0]


@pytest.mark.spec("056")
@pytest.mark.parametrize("born", [date(2027, 3, 2), date(2031, 1, 1)])
def test_future_date_of_birth_is_refused_and_writes_nothing(rt, born):
    app = intake.create_application(rt, by=USER, channel="online")
    party = intake.add_party(rt, app, {}, "applicant", "primary", True, by=USER).party_id
    before = _fact_count(rt)
    with pytest.raises(FactError, match="party.date_of_birth") as refused:
        record_facts(
            rt,
            "party",
            party,
            {"legal_name": "Example Person", "date_of_birth": born},
            by=USER,
            source="applicant_stated",
        )
    assert refused.value.field == "party.date_of_birth"
    assert _fact_count(rt) == before
    assert events_of(rt, app, "EV-02") == []


@pytest.mark.spec("056")
@pytest.mark.parametrize("born", [date(2027, 3, 1), date(1988, 4, 12), "Unknown"])
def test_date_of_birth_up_to_today_is_accepted(rt, born):
    app = intake.create_application(rt, by=USER, channel="online")
    party = intake.add_party(rt, app, {}, "applicant", "primary", True, by=USER).party_id
    record_facts(rt, "party", party, {"date_of_birth": born}, by=USER, source="applicant_stated")
    assert rt.store.get("party", party, "date_of_birth") is not None


@pytest.mark.spec("056")
def test_operations_refuse_a_future_date_of_birth(seeded_rt):
    """Case EC-09 of the system test: both operations that write a party refuse the date."""
    rt = seeded_rt
    app = intake.create_application(rt, by=USER, channel="online")
    party = intake.add_party(rt, app, {}, "applicant", "primary", True, by=USER).party_id
    counts = (
        "SELECT (SELECT COUNT(*) FROM fact), (SELECT COUNT(*) FROM party), (SELECT COUNT(*) FROM application_party)"
    )
    before = tuple(rt.conn.execute(counts).fetchone())
    born = {"date_of_birth": "2031-01-01"}
    outcomes = [
        call_operation(
            rt,
            "u-officer",
            "facts.record",
            path={"entity": "party", "entity_id": party},
            body={"values": born, "source": "applicant_stated"},
        ),
        call_operation(
            rt,
            "u-officer",
            "applications.add_party",
            path={"application_id": app},
            body={
                "party": {"legal_name": "Example Person", **born},
                "role": "co_applicant",
                "liability": "primary",
                "signs_note": True,
            },
        ),
    ]
    for outcome in outcomes:
        assert outcome.status == 422
        assert outcome.data["error"]["code"] == "invalid_fact"
        assert "party.date_of_birth" in outcome.data["error"]["fields"]
    assert tuple(rt.conn.execute(counts).fetchone()) == before

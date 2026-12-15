"""Valuation service: order, complete (EV-08) and rely on one valuation (requirements 016, 037, 054)."""

from datetime import date

import pytest

from los.errors import FactError
from los.services import intake, valuation
from los.workflow.events import events_of

USER = "u1"
PURPOSE = {"use_of_proceeds": "purchase_dwelling", "purpose_class": "personal_family_household", "amount": "50000.00"}


CONFIRMED = {
    "credential": "state_licensed",
    "independence_attestation": True,
    "no_target_value_certification": True,
}


@pytest.mark.spec("053")
@pytest.mark.parametrize("role", ["applicant", "borrower", "guarantor", "seller", "collateral_owner"])
def test_a_party_of_the_application_is_not_the_evaluator(rt, role):
    app, collateral_id = collateral(rt)
    person = {"party_kind": "individual", "legal_name": "Pat Example"}
    link = intake.add_party(rt, app, person, role, "none", False, by=USER)
    with pytest.raises(FactError, match="614.4255"):
        valuation.order_valuation(rt, collateral_id, by=USER, evaluator_party_id=link.party_id)


@pytest.mark.spec("053")
def test_the_result_of_an_appraisal_needs_the_confirmations(rt):
    _, collateral_id = collateral(rt)
    valuation_id = valuation.order_valuation(rt, collateral_id, by=USER, evaluator_party_id="p1")
    with pytest.raises(FactError, match=r"614\.4250\(a\)\(7\)"):
        valuation.complete_valuation(rt, valuation_id, {"valuation_kind": "appraisal"}, by=USER)
    assert rt.store.get("valuation", valuation_id, "completed_at") is None
    valuation.complete_valuation(rt, valuation_id, {"valuation_kind": "avm", "value": "80000.00"}, by=USER)


def collateral(rt):
    app = intake.create_application(rt, by=USER, channel="in_person")
    request = intake.add_credit_request(rt, app, {"requested_amount": "50000.00"}, [PURPOSE], by="u1")
    collateral_id, _ = intake.add_collateral(
        rt, request, {"collateral_type": "dwelling_1_4"}, {"lien_position": 1}, by=USER
    )
    return app, collateral_id


@pytest.mark.spec("016")
def test_order_valuation_records_the_ordering_user(rt):
    _, collateral_id = collateral(rt)
    valuation_id = valuation.order_valuation(rt, collateral_id, by="u2", evaluator_party_id="p1")
    fact = rt.store.get("valuation", valuation_id, "evaluator_party_id")
    assert fact.collected_by == "u2"
    assert fact.value == "p1"


def test_order_needs_a_linked_collateral(rt):
    with pytest.raises(FactError):
        valuation.order_valuation(rt, "nothing", by=USER, evaluator_party_id="p1")


def test_completion_rejects_missing_report_without_recording_a_version(rt):
    app, collateral_id = collateral(rt)
    valuation_id = valuation.order_valuation(rt, collateral_id, by=USER, evaluator_party_id="p1")
    with pytest.raises(FactError, match="source document"):
        valuation.complete_valuation(
            rt, valuation_id, {"valuation_kind": "appraisal", **CONFIRMED}, by=USER, document_id="missing"
        )
    assert rt.store.get("valuation", valuation_id, "completed_at") is None
    assert not events_of(rt, app, "EV-08")


@pytest.mark.spec("016", "054")
def test_complete_valuation_sets_time_and_records_ev08(rt):
    app, collateral_id = collateral(rt)
    valuation_id = valuation.order_valuation(rt, collateral_id, by=USER, evaluator_party_id="p1")
    valuation.complete_valuation(
        rt,
        valuation_id,
        {"valuation_kind": "appraisal", "value": "80000.00", "effective_date": date(2027, 2, 20), **CONFIRMED},
        by=USER,
    )
    completed = rt.store.get("valuation", valuation_id, "completed_at")
    (event,) = events_of(rt, app, "EV-08")
    assert event.occurred_at == completed.value
    assert event.payload == {"valuation_id": valuation_id}


@pytest.mark.spec("037")
def test_exactly_one_valuation_is_relied_on(rt):
    _, collateral_id = collateral(rt)
    first = valuation.order_valuation(rt, collateral_id, by=USER, evaluator_party_id="p1")
    second = valuation.order_valuation(rt, collateral_id, by=USER, evaluator_party_id="p2")

    def flags():
        return [rt.store.get("valuation", v, "relied_on_for_decision") for v in (first, second)]

    valuation.mark_relied_on(rt, first, by=USER)
    assert [f.value for f in flags()] == [True, False]
    valuation.mark_relied_on(rt, second, by=USER)
    assert [f.value for f in flags()] == [False, True]


def test_completion_rejects_the_recorded_credit_decider(rt):
    from los.services.facts import create_row

    app, collateral_id = collateral(rt)
    valuation_id = valuation.order_valuation(rt, collateral_id, by=USER, evaluator_party_id="p1")
    rt.conn.execute(
        "INSERT INTO app_user (user_id, display_name, roles, party_id) VALUES ('decider', 'Example', '[]', 'p1')"
    )
    decision = create_row(rt, "credit_decision", by=USER, parents={"application_id": app})
    rt.store.set("credit_decision", decision, "decided_by", ["decider"], source="staff_observed", collected_by=USER)
    with pytest.raises(FactError, match="credit decision"):
        valuation.complete_valuation(rt, valuation_id, {"valuation_kind": "appraisal", **CONFIRMED}, by=USER)
    assert rt.store.get("valuation", valuation_id, "completed_at") is None

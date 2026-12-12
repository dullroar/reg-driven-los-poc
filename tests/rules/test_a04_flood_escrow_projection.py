"""The loan and form views keep the unoverridden escrow evidence in scope."""

from datetime import date

import pytest

from los.rules import determinations
from los.rules.base import Result, RuleContext
from los.rules.engine import refresh_flood_escrow
from los.rules.flood_escrow_projection import request_escrow
from los.services.facts import create_row
from los.types import UNKNOWN

pytestmark = pytest.mark.spec("AR-16", "164", "DT-1")


def _row(rt, entity, row_id, **parents):
    return create_row(rt, entity, by="fixture", entity_id=row_id, parents=parents)


def _loan(rt, *link_ids):
    _row(rt, "application", "A")
    _row(rt, "credit_request", "R", application_id="A")
    for link in link_ids:
        _row(rt, "collateral", f"C-{link}")
        _row(rt, "collateral_link", link, credit_request_id="R", collateral_id=f"C-{link}")
        _row(rt, "structure", f"B-{link}", collateral_id=f"C-{link}")
        _row(rt, "flood_determination", f"F-{link}", collateral_id=f"C-{link}")


def _result(rt, link, required, notice, bases=(), *, outcome="designated_loan", policy="P"):
    return determinations.store(
        rt.conn,
        "AR-16",
        link,
        Result(
            outcome,
            details={
                "escrow_required": required,
                "escrow_notice_required": notice,
                "escrow_notice_conditional": notice is True and required is False,
                "local_buildings": [{"determination_id": f"F-{link}", "structure_id": f"B-{link}"}],
                "escrow_policies": [
                    {
                        "policy_id": policy,
                        "building_id": f"B-{link}",
                        "structure_id": f"B-{link}",
                        "determination_id": f"F-{link}",
                        "escrow_required": required,
                        "exception_bases": list(bases),
                        "escrow_notice_required": notice,
                    }
                ],
            },
        ),
        RuleContext.for_test(),
        rt.clock,
    )


@pytest.mark.parametrize("current,conditional", [("1", "2"), ("2", "1")])
def test_flood_escrow_loan_joins_each_link_without_using_iteration_order(rt, current, conditional):
    _loan(rt, "1", "2")
    _result(rt, conditional, False, True, ["association_policy"])
    _result(rt, current, True, True)

    found = request_escrow(rt, "R")
    assert found.required is True and found.notice_required is True
    assert found.required_collateral_ids == (f"C-{current}",)
    assert found.conditional_collateral_ids == (f"C-{conditional}",)
    assert set(found.collateral_ids) == {"C-1", "C-2"}
    assert not found.unknown_notice


@pytest.mark.parametrize("known", [True, False])
def test_flood_escrow_missing_result_is_unknown_unless_another_link_needs_escrow(rt, known):
    _loan(rt, "1", "2")
    _result(rt, "2", known, known)

    found = request_escrow(rt, "R")
    assert found.required == (True if known else UNKNOWN)
    assert found.notice_required == (True if known else UNKNOWN)
    assert found.unknown_notice


@pytest.mark.parametrize("actual", [True, UNKNOWN])
def test_flood_escrow_approved_override_preserves_rule_policy_and_form_evidence(rt, actual):
    _loan(rt, "1")
    original = _result(rt, "1", actual, actual, outcome="indeterminate" if actual == UNKNOWN else "designated_loan")
    refresh_flood_escrow(rt, "1", "fixture")
    before = rt.store.get("flood_determination", "F-1", "escrow_required")
    override = determinations.request_override(rt.conn, original, "exempt", "Credit control approval.", "officer")
    determinations.approve_override(rt.conn, override, "compliance", "Delegated approver", rt.clock)
    refresh_flood_escrow(rt, "1", "compliance")

    assert determinations.effective_outcome(rt.conn, "AR-16", "1") == "exempt"
    assert determinations.current(rt.conn, "AR-16", "1").determination_id == original
    assert request_escrow(rt, "R").required == actual
    assert rt.store.get("flood_determination", "F-1", "escrow_required") == before
    assert before.value == actual
    evidence = rt.store.get("flood_determination", "F-1", "escrow_exception_bases").value
    assert [(entry["credit_request_id"], entry["policy_id"], entry["escrow_required"]) for entry in evidence] == [
        ("R", "P", actual)
    ]


def test_flood_escrow_two_forms_on_one_collateral_keep_separate_basis_and_state(rt):
    _loan(rt, "1")
    _row(rt, "structure", "B-2", collateral_id="C-1")
    _row(rt, "flood_determination", "F-2", collateral_id="C-1")
    for index in (1, 2):
        rt.store.set(
            "flood_determination", f"F-{index}", "structure_id", f"B-{index}", source="seed", collected_by="fixture"
        )

    def evidence(ix, required, bases):
        return {
            "policy_id": f"P-{ix}",
            "building_id": f"B-{ix}",
            "structure_id": f"B-{ix}",
            "determination_id": f"F-{ix}",
            "escrow_required": required,
            "exception_bases": bases,
            "escrow_notice_required": True,
        }

    determinations.store(
        rt.conn,
        "AR-16",
        "1",
        Result(
            "designated_loan",
            details={
                "escrow_required": True,
                "escrow_notice_required": True,
                "escrow_notice_conditional": False,
                "escrow_policies": [evidence(1, True, []), evidence(2, False, ["association_policy"])],
            },
        ),
        RuleContext.for_test(),
        rt.clock,
    )
    refresh_flood_escrow(rt, "1", "fixture")

    def value(form, name):
        return rt.store.get("flood_determination", form, name).value

    assert value("F-1", "escrow_required") is True
    assert value("F-1", "escrow_exception_basis") == "none"
    assert value("F-2", "escrow_required") is False
    assert value("F-2", "escrow_exception_basis") == "association_policy"
    assert request_escrow(rt, "R").required is True


def test_flood_escrow_holds_an_older_assessment_when_a_newer_scoped_form_arrives(rt):
    _loan(rt, "1")
    rt.store.listeners.clear()  # Model an existing snapshot not yet evaluated against the new form.
    for form, decided in (("F-1", date(2027, 1, 2)), ("newer", date(2027, 2, 3))):
        if form == "newer":
            _row(rt, "flood_determination", form, collateral_id="C-1")
        rt.store.set("flood_determination", form, "structure_id", "B-1", source="seed", collected_by="fixture")
        rt.store.set("flood_determination", form, "determination_date", decided, source="seed", collected_by="fixture")
        if form == "F-1":
            earlier = _result(rt, "1", True, True)
            assert request_escrow(rt, "R").notice_required is True

    assert request_escrow(rt, "R").notice_required == UNKNOWN
    assert determinations.current(rt.conn, "AR-16", "1").determination_id == earlier

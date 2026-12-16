"""Exercise collateral mappings through the request snapshot with real stored evidence."""

import json
from datetime import date
from decimal import Decimal

import pytest

from los.review.contract import _request, _wire, canonical
from los.review.snapshot import snapshot
from los.services.facts import create_row
from los.workflow.events import TRID_ELEMENTS, record_event, record_trid_element
from tests.review.test_ybs_owner_inventory import (
    entity_rt,  # noqa: F401
)

APP = "s01-app-1"
REQUEST = "s01-cr-1"


def _selected(rt, app=APP, request=REQUEST):
    result = snapshot(rt, app, request, "examiner")
    lock, docs, _ = _wire()
    _request(
        result,
        lock,
        docs["contracts/request-1.1.schema.json"],
        docs["contracts/ybs-evidence-1.1.schema.json"],
        docs["contracts/native/ybs.json"],
    )
    return result


def _case(request, name):
    return next(item for item in request["cases"] if item["domain"] == name)


def _booked(
    rt,
    *,
    amount="250000.00",
    term=None,
    before_origin=None,
    executed=True,
    origin_source="system_derived",
    closer="u-officer",
):
    if term is not None:
        rt.store.set(
            "credit_request",
            REQUEST,
            "term_months",
            term,
            source="staff_observed",
            collected_by="u-officer",
            change_reason="Synthetic term",
        )
    for element in TRID_ELEMENTS:
        record_trid_element(rt, APP, element, by="u-officer")
    rt.clock.advance(hours=1)
    moment = rt.clock.now()
    from los.workflow.terms import record_terms

    terms = {
        "amount": amount,
        "rate": "5.25",
        "maturity_date": "2037-03-01",
        "first_payment_date": "2027-04-01",
        "accrual_basis": "actual_365",
        "payment_frequency": "monthly",
        "payment_amount": "1000",
    }
    for stage in ("approved", "executed") if executed else ("approved",):
        record_terms(rt, REQUEST, stage, terms, by="u-officer")
    valuation = create_row(rt, "valuation", by="u-officer", parents={"collateral_id": "s01-col-1"})
    rt.store.set(
        "valuation", valuation, "relied_on_for_decision", True, source="staff_observed", collected_by="u-officer"
    )
    completed = record_event(rt, APP, "EV-08", by="u-officer", payload={"valuation_id": valuation})
    rt.conn.execute(
        "INSERT INTO valuation_version VALUES (?, ?, ?, NULL, ?, ?, '{}', NULL, '{}', '', ?, ?, 'original')",
        (
            completed.event_id,
            valuation,
            APP,
            json.dumps([REQUEST]),
            json.dumps({"valuation_kind": "appraisal", "effective_date": "2027-03-01"}),
            "u-officer",
            moment.isoformat(),
        ),
    )
    record_event(rt, APP, "EV-10", by="u-officer", payload={"decision": "approve", "approved_request_ids": [REQUEST]})
    building = create_row(rt, "structure", by="u-officer", parents={"collateral_id": "s01-col-1"})
    rt.store.set("structure", building, "structure_kind", "building", source="staff_observed", collected_by="u-officer")
    flood = create_row(rt, "flood_determination", by="u-officer", parents={"collateral_id": "s01-col-1"})
    for name, value in (("structure_id", building), ("determination_date", date(2027, 3, 1)), ("in_sfha", "Y")):
        rt.store.set("flood_determination", flood, name, value, source="staff_observed", collected_by="u-officer")
    if before_origin is not None:
        before_origin(rt, building)
    rt.clock.advance(hours=1)
    now = rt.clock.now()
    loan = create_row(rt, "loan", by="u-officer", parents={"credit_request_id": REQUEST})
    rt.store.set("loan", loan, "consummated_at", now, source=origin_source, collected_by="u-officer")
    record_event(rt, APP, "EV-16", by=closer, occurred_at=now, payload={"consummation_date": now.date().isoformat()})
    return valuation, building, flood


def test_recorded_collateral_cases_route_with_provenance_and_missing_values(seeded_rt, monkeypatch):
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    valuation, _, flood = _booked(seeded_rt)
    before = _selected(seeded_rt)
    cev, hvcre, fzd = (_case(before, name) for name in ("cev", "hvcre", "fzd"))
    assert cev["state"] == hvcre["state"] == fzd["state"] == "ready"
    assert cev["case"]["transaction_value"] == Decimal("250000.00")
    assert cev["case"]["collateral"][0]["evaluation"]["kind"] == "appraisal"
    assert hvcre["case"]["credit_facility_amount"] == 250000
    assert hvcre["case"]["secured_by_land_or_improved_real_property"] is True
    assert fzd["case"]["term_months"] == 360 and fzd["case"]["sfha"]["in_sfha"] is True
    for name in ("cev", "hvcre", "fzd"):
        evidence = [item for item in before["evidence"] if item["domain"] == name]
        assert evidence and all(item["request_ref"] == before["request_ref"] for item in evidence)
        assert all(
            item["source_ref"].startswith("ref-") and item["source_version"].startswith("ref-") for item in evidence
        )
    assert b"s01-cr-1" not in canonical(before)
    assert "loan_balance" not in fzd["case"]
    seeded_rt.clock.advance(hours=1)
    seeded_rt.store.set(
        "flood_determination",
        flood,
        "in_sfha",
        "N",
        source="staff_observed",
        collected_by="u-officer",
        change_reason="Correction",
    )
    changed = _selected(seeded_rt)
    assert "sfha" not in _case(changed, "fzd")["case"]
    seeded_rt.store.set(
        "valuation",
        valuation,
        "relied_on_for_decision",
        False,
        source="staff_observed",
        collected_by="u-officer",
        change_reason="Correction",
    )
    assert _case(_selected(seeded_rt), "cev")["state"] != "ready"


def test_unbooked_and_foreign_request_stay_separate(seeded_rt, monkeypatch):
    from los.operations.registry import NotFound

    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    result = _selected(seeded_rt)
    for name in ("cev", "hvcre", "fzd", "ybs"):
        assert _case(result, name)["state"] != "ready"
        assert not any(item["domain"] == name for item in result["evidence"])
    with pytest.raises(NotFound):
        _selected(seeded_rt, "s01-app-1", "another-request")


def test_documented_entity_owner_snapshot_fails_closed_on_source_change(entity_rt, monkeypatch):  # noqa: F811
    from datetime import timedelta

    from tests.review.test_ybs_owner_inventory import (
        APP as app,
    )
    from tests.review.test_ybs_owner_inventory import (
        DAY,
        RELATION,
        _observation,
        _save,
    )
    from tests.review.test_ybs_owner_inventory import (
        REQUEST as request,
    )

    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    doc, statement = _observation(entity_rt)
    _save(entity_rt, doc, statement)
    assert _case(_selected(entity_rt, app, request), "ybs")["state"] != "ready"
    entity_rt.clock.set(DAY + timedelta(hours=1))
    origin = entity_rt.clock.now()
    loan = create_row(entity_rt, "loan", by="u-officer", parents={"credit_request_id": request})
    entity_rt.store.set("loan", loan, "consummated_at", origin, source="staff_observed", collected_by="u-officer")
    record_event(entity_rt, app, "EV-16", by="u-officer", occurred_at=origin)
    scoped = _selected(entity_rt, app, request)
    item = _case(scoped, "ybs")
    assert item["state"] == "ready"
    owner = item["supplement"]["entities"][0]["owners"][0]
    assert owner["beneficial_ownership"] == 100 and owner["votes"] == 100
    assert all("annual_gross_cash_farm_income" not in subject for subject in item["case"]["subjects"])
    assert any(e["domain"] == "ybs" and e["field"].endswith("/beneficial_ownership") for e in scoped["evidence"])
    entity_rt.clock.set(origin + timedelta(minutes=1))
    from los.services.facts import record_facts

    record_facts(
        entity_rt,
        "party_relationship",
        RELATION,
        {"ownership_pct": "0.99"},
        by="u-officer",
        source="document",
        change_reason="Synthetic change",
    )
    changed = _selected(entity_rt, app, request)
    assert _case(changed, "ybs")["state"] != "ready"
    assert not any(e["domain"] == "ybs" for e in changed["evidence"])


@pytest.mark.parametrize(("amount", "small"), [("349999.99", True), ("350000.00", False), ("350000.01", False)])
def test_normal_ybs_candidate_keeps_exact_cents_without_wire_income(seeded_rt, monkeypatch, amount, small):
    from los.rules.base import RuleContext, evaluate
    from los.rules.sources import DatabaseSource
    from los.services.facts import record_facts
    from los.web.deps import money
    from tests.rules.test_ar14 import ybs_scope

    rt = seeded_rt
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    for entity, identity, key, value in (
        ("credit_request", REQUEST, "fca_lending_authority", "producer"),
        ("credit_request", REQUEST, "ybs_reporting_basis", ybs_scope()),
        ("credit_request", REQUEST, "expected_closing_date", date(2027, 3, 1)),
        ("party", "s01-party-1", "owns_agricultural_land", "Y"),
        ("party", "s01-party-1", "year_began_farming", 1990),
    ):
        rt.store.set(entity, identity, key, value, source="staff_observed", collected_by="u-officer")
    statement = create_row(rt, "financial_statement", by="u-officer", parents={"party_id": "s01-party-1"})
    for key, value in (("period_end", date(2026, 12, 31)), ("statement_type", "income_statement")):
        rt.store.set("financial_statement", statement, key, value, source="staff_observed", collected_by="u-officer")
    line = create_row(rt, "income_line", by="u-officer", parents={"financial_statement_id": statement})
    record_facts(
        rt,
        "income_line",
        line,
        {"amount": amount, "ownership_share_pct": "1", "agricultural": True},
        by="u-officer",
        source="document",
    )
    result = evaluate("AR-14", RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), rt.clock.today()), REQUEST)
    assert result.details["candidate_small"] is small
    assert result.details["candidate_income"] == amount
    assert result.details["joined_evidence_status"] == "review_required"
    assert money(None, Decimal(amount)) == f"{Decimal(amount):,.2f} USD"
    case = _case(_selected(rt), "ybs")
    assert case["state"] != "ready"


@pytest.mark.parametrize("day", ["2026-01-01", "2026-01-02"])
def test_hvcre_transition_uses_actual_origin_without_inferring_classification(rt, monkeypatch, day):
    from datetime import datetime
    from zoneinfo import ZoneInfo

    from los.db.loader import load_seed
    from tests.conftest import SEED_DIR

    rt.clock.set(datetime.fromisoformat(day + "T09:00:00").replace(tzinfo=ZoneInfo("America/Chicago")))
    load_seed(rt.conn, rt.catalog, rt.store, SEED_DIR)
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    _booked(rt)
    case = _case(_selected(rt), "hvcre")
    assert case["state"] == "ready" and case["case"]["loan_date"] == day
    assert "material_change_after_closing" not in case["case"]
    assert "project_type" not in case["case"]


@pytest.mark.parametrize("term", [12, 13])
def test_flood_small_loan_term_is_recorded_without_inventing_original_principal(seeded_rt, monkeypatch, term):
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    _booked(seeded_rt, amount="5000.00", term=term)
    case = _case(_selected(seeded_rt), "fzd")
    assert case["state"] == "ready" and case["case"]["term_months"] == term
    assert case["case"]["original_principal_balance"] == Decimal("5000.00")
    assert "loan_balance" not in case["case"]


def test_fractional_executed_facility_is_not_rounded_for_hvcre(seeded_rt, monkeypatch):
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    _booked(seeded_rt, amount="250000.01")
    result = _selected(seeded_rt)
    assert _case(result, "hvcre")["state"] != "ready"
    assert not any(e["domain"] == "hvcre" for e in result["evidence"])
    assert _case(result, "cev")["case"]["transaction_value"] == Decimal("250000.01")


def test_ybs_overlap_is_carried_as_attested_not_resolved(entity_rt, monkeypatch):  # noqa: F811
    from datetime import timedelta

    from tests.review.test_ybs_owner_inventory import APP as app
    from tests.review.test_ybs_owner_inventory import DAY, _observation, _save
    from tests.review.test_ybs_owner_inventory import REQUEST as request

    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    doc, statement = _observation(entity_rt)
    _save(entity_rt, doc, {**statement, "overlap": True})
    entity_rt.clock.set(DAY + timedelta(hours=1))
    origin = entity_rt.clock.now()
    loan = create_row(entity_rt, "loan", by="u-officer", parents={"credit_request_id": request})
    entity_rt.store.set("loan", loan, "consummated_at", origin, source="staff_observed", collected_by="u-officer")
    record_event(entity_rt, app, "EV-16", by="u-officer", occurred_at=origin)
    item = _case(_selected(entity_rt, app, request), "ybs")
    assert item["state"] == "ready"
    assert item["supplement"]["entities"][0]["overlap"] is True
    assert all("annual_gross_cash_farm_income" not in subject for subject in item["case"]["subjects"])


def test_non_closely_held_entity_does_not_inherit_owner_ybs_flags():
    from tests.rules.test_ar14 import context, entity, owner, run

    result = run(
        context(
            entity("E1", closely_held="N", income="349999.99"),
            owners=[owner("P1", "E1", born=date(2000, 1, 1), began=2026)],
        )
    )
    assert result.details["young"] is False and result.details["beginning"] is False
    assert result.details["small"] is False


@pytest.mark.parametrize("amount", ["250000.00", "250000.01", "1000000.00", "1000000.01"])
def test_cev_amount_boundaries_are_exact_facts_without_appraisal_conclusion(seeded_rt, monkeypatch, amount):
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    _booked(seeded_rt, amount=amount)
    result = _selected(seeded_rt)
    item = _case(result, "cev")
    assert item["state"] == "ready"
    assert item["case"]["transaction_value"] == Decimal(amount)
    assert "appraisal_exception_relied_on" not in item["case"]
    decoded = json.loads(canonical(item), parse_float=Decimal)
    assert Decimal(decoded["case"]["transaction_value"]) == Decimal(amount)


def test_flood_contents_use_pledged_building_and_exact_policy_evidence(seeded_rt, monkeypatch):
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")

    def create_contents(rt, building):
        rt.store.set(
            "credit_request",
            REQUEST,
            "flood_contents_collateral",
            {
                "pledged": True,
                "building_id": building,
                "reference": "Synthetic schedule",
                "nfip_limit": "100000.00",
                "insurable_value": "80000.00",
            },
            source="staff_observed",
            collected_by="u-officer",
        )
        policy = create_row(rt, "insurance_policy", by="u-officer", parents={"collateral_id": "s01-col-1"})
        for key, value in (
            ("coverage_type", "flood"),
            ("policy_kind", "nfip"),
            ("flood_contents_building_id", building),
            ("contents_coverage", Decimal("50000.00")),
            ("building_coverage", Decimal("250000.00")),
            ("building_allocations", {building: "250000.00"}),
            ("effective_date", date(2027, 3, 1)),
            ("expiry_date", date(2028, 3, 1)),
        ):
            rt.store.set("insurance_policy", policy, key, value, source="staff_observed", collected_by="u-officer")

    _booked(seeded_rt, before_origin=create_contents)
    result = _selected(seeded_rt)
    case = _case(result, "fzd")["case"]
    assert case["collateral"]["personal_property"] is True
    assert case["insurance"]["personal_property_max_available_coverage"] == Decimal("80000.00")
    assert case["insurance"]["personal_property_coverage_amount"] == Decimal("50000.00")
    assert case["insurance"]["coverage_amount"] == Decimal("250000.00")
    assert any(
        e["domain"] == "fzd" and e["field"] == "/insurance/personal_property_coverage_amount"
        for e in result["evidence"]
    )


def test_hvcre_crops_does_not_imply_no_real_estate_security(seeded_rt, monkeypatch):
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    seeded_rt.store.set(
        "collateral",
        "s01-col-1",
        "collateral_type",
        "crops",
        source="staff_observed",
        collected_by="u-officer",
        change_reason="Synthetic collateral",
    )
    _booked(seeded_rt)
    item = _case(_selected(seeded_rt), "hvcre")
    assert item["state"] == "ready" and "secured_by_land_or_improved_real_property" not in item["case"]


@pytest.mark.parametrize("amount", ["4999.99", "5000.00", "5000.01"])
@pytest.mark.parametrize("term", [12, 13])
def test_flood_original_principal_and_term_boundaries_are_exact(seeded_rt, monkeypatch, amount, term):
    from los.review.snapshot import _ref

    secret = "s" * 32
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", secret)
    _booked(seeded_rt, amount=amount, term=term)
    result = _selected(seeded_rt)
    case = _case(result, "fzd")["case"]
    assert case["original_principal_balance"] == Decimal(amount) and case["term_months"] == term
    proof = next(
        item
        for item in result["evidence"]
        if item["domain"] == "fzd" and item["field"] == "/original_principal_balance"
    )
    term_id = seeded_rt.conn.execute(
        "SELECT term_set_id FROM term_set WHERE credit_request_id=? AND stage='executed'", (REQUEST,)
    ).fetchone()[0]
    assert proof["source_ref"] == _ref(secret.encode(), "flood-source", f"term:{term_id}")
    assert proof["source_version"] == _ref(secret.encode(), "flood-version", f"term:{term_id}")
    assert proof["request_ref"] == result["request_ref"] and proof["unit"] == "USD"
    assert Decimal(json.loads(canonical(case), parse_float=Decimal)["original_principal_balance"]) == Decimal(amount)


def test_flood_original_principal_omits_missing_foreign_or_late_terms(seeded_rt, monkeypatch):
    from los.workflow.terms import record_terms

    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    _booked(seeded_rt, executed=False)
    assert "original_principal_balance" not in _case(_selected(seeded_rt), "fzd")["case"]
    other_app = create_row(seeded_rt, "application", by="u-officer")
    other_request = create_row(seeded_rt, "credit_request", by="u-officer", parents={"application_id": other_app})
    terms = {
        "amount": "5000.00",
        "rate": "5.25",
        "maturity_date": "2037-03-01",
        "first_payment_date": "2027-04-01",
        "accrual_basis": "actual_365",
        "payment_frequency": "monthly",
        "payment_amount": "1000",
    }
    record_terms(seeded_rt, other_request, "executed", terms, by="u-officer")
    result = _selected(seeded_rt)
    assert "original_principal_balance" not in _case(result, "fzd")["case"]
    assert not any(e["domain"] == "fzd" and e["field"] == "/original_principal_balance" for e in result["evidence"])
    seeded_rt.clock.advance(hours=1)
    record_terms(seeded_rt, REQUEST, "executed", terms, by="u-officer")
    assert "original_principal_balance" not in _case(_selected(seeded_rt), "fzd")["case"]


def test_flood_original_principal_omits_ambiguous_executed_terms(seeded_rt, monkeypatch):
    from los.workflow.terms import record_terms

    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    _booked(seeded_rt, amount="5000.00")
    assert _case(_selected(seeded_rt), "fzd")["case"]["original_principal_balance"] == Decimal("5000.00")
    seeded_rt.clock.advance(hours=1)
    terms = {
        "amount": "4999.99",
        "rate": "5.25",
        "maturity_date": "2037-03-01",
        "first_payment_date": "2027-04-01",
        "accrual_basis": "actual_365",
        "payment_frequency": "monthly",
        "payment_amount": "1000",
    }
    record_terms(seeded_rt, REQUEST, "executed", terms, by="u-officer")
    result = _selected(seeded_rt)
    assert "original_principal_balance" not in _case(result, "fzd")["case"]
    assert not any(e["domain"] == "fzd" and e["field"] == "/original_principal_balance" for e in result["evidence"])


@pytest.mark.parametrize("amount", ["0.00", "-1.00"])
def test_flood_original_principal_omits_nonpositive_executed_amount(seeded_rt, monkeypatch, amount):
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    _booked(seeded_rt, amount=amount)
    item = _case(_selected(seeded_rt), "fzd")
    assert item["state"] == "ready" and "original_principal_balance" not in item["case"]


@pytest.mark.parametrize("mismatch", ["fact_source", "event_actor"])
def test_flood_original_principal_requires_closing_provenance(seeded_rt, monkeypatch, mismatch):
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    _booked(
        seeded_rt,
        origin_source="staff_observed" if mismatch == "fact_source" else "system_derived",
        closer="other-user" if mismatch == "event_actor" else "u-officer",
    )
    result = _selected(seeded_rt)
    assert "original_principal_balance" not in _case(result, "fzd")["case"]
    assert not any(e["domain"] == "fzd" and e["field"] == "/original_principal_balance" for e in result["evidence"])

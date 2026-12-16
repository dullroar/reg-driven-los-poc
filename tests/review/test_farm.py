"""Scoped farm evidence flows through the released review snapshot."""

import json
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

import pytest

from los.operations.registry import NotFound
from los.review.snapshot import snapshot
from los.services.facts import create_row, record_facts
from los.workflow.events import record_event
from los.workflow.terms import record_terms

APP = "s01-app-1"
REQUEST = "s01-cr-1"
PARTY = "s01-party-1"
PURPOSE = "s01-pa-1"


@pytest.fixture
def farm(seeded_rt, monkeypatch):
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    return seeded_rt


def case(rt, domain, request=REQUEST):
    data = snapshot(rt, APP, request, "examiner")
    return next(item for item in data["cases"] if item["domain"] == domain), data


def record(rt, entity, identity, values):
    record_facts(rt, entity, identity, values, by="u-officer", source="document", change_reason="Synthetic evidence")


def decision(rt):
    ident = create_row(rt, "credit_decision", by="u-officer", parents={"application_id": APP})
    record(rt, "credit_decision", ident, {"decision": "approve", "decided_at": rt.clock.now()})
    return ident


def booked_operating(rt):
    record(rt, "purpose_allocation", PURPOSE, {"use_of_proceeds": "operating_inputs"})
    record_terms(
        rt,
        REQUEST,
        "executed",
        {
            "amount": "250000.00",
            "rate": "5.250",
            "maturity_date": "2037-03-01",
            "first_payment_date": "2027-04-01",
            "accrual_basis": "actual_365",
            "payment_frequency": "monthly",
            "payment_amount": "2500.00",
        },
        by="u-officer",
    )
    loan = create_row(rt, "loan", by="u-officer", parents={"credit_request_id": REQUEST})
    record(rt, "loan", loan, {"consummated_at": rt.clock.now()})
    record_event(rt, APP, "EV-16", by="u-officer", occurred_at=rt.clock.now())
    return loan


def test_brr_snapshot_uses_selected_amount_and_omits_unrecorded_rights(farm):
    first, wire = case(farm, "brr")
    assert first["case"]["application_date"] == "2027-02-26"
    assert first["case"]["requested_amount"] == Decimal("250000.00")
    assert "decision" not in first["case"] and "rate_review_notice" not in first["case"]
    assert "secondary_market" not in first["case"]
    assert "subject_to_tila" not in first["case"]
    assert "recipient_designation" not in first["case"]
    evidence = [e for e in wire["evidence"] if e["domain"] == "brr"]
    assert any(e["field"] == "/requested_amount" and e["unit"] == "USD" for e in evidence)
    assert all(e["request_ref"] == wire["request_ref"] for e in evidence)
    record(farm, "credit_request", REQUEST, {"requested_amount": Decimal("250001.00")})
    changed, _ = case(farm, "brr")
    assert changed["case"]["requested_amount"] == Decimal("250001.00")
    assert "approved_amount" not in changed["case"]


def test_elig_snapshot_uses_one_primary_borrower_and_recorded_facts(farm):
    first, _ = case(farm, "elig")
    assert first["state"] == "not_run"
    record(farm, "party", PARTY, {"produces_agricultural_products": "Y", "owns_agricultural_land": "N"})
    decision(farm)
    mapped, wire = case(farm, "elig")
    assert mapped["case"] == {
        "transaction_date": "2027-03-01",
        "borrower_type": "individual",
        "citizenship_status": "us_citizen",
        "owns_agricultural_land": False,
        "produces_agricultural_products": True,
    }
    assert "eligibility_basis" not in mapped["case"]
    assert "total_credit_primarily_agricultural" not in mapped["case"]
    assert all(e["request_ref"] == wire["request_ref"] for e in wire["evidence"] if e["domain"] == "elig")
    record(farm, "party", PARTY, {"produces_agricultural_products": "N"})
    changed_fact, _ = case(farm, "elig")
    assert changed_fact["case"]["produces_agricultural_products"] is False
    record(farm, "application_party", "s01-ap-1", {"liability": "secondary"})
    changed, _ = case(farm, "elig")
    assert changed["state"] == "not_run"


def test_booked_farm_maps_territory_and_limit_without_portfolio_inference(farm):
    for domain in ("terr", "llim"):
        assert case(farm, domain)[0]["state"] == "not_run"
    loan = booked_operating(farm)
    terr, wire = case(farm, "terr")
    assert terr["case"] == {
        "review_date": "2027-03-01",
        "loan_date": "2027-03-01",
        "lender_kind": "agricultural_credit_association",
        "transaction_kind": "loan",
    }
    assert "operations_location" not in terr["case"]
    assert "similar_credit_institutions" not in terr["case"]
    llim, _ = case(farm, "llim")
    assert llim["case"] == {
        "review_date": "2027-03-01",
        "loan_date": "2027-03-01",
        "limit_base_amount": Decimal("200000000"),
        "limit_base_as_of_date": "2027-02-28",
    }
    assert "borrower_loans" not in llim["case"] and "related_borrowers" not in llim["case"]
    assert all(e["request_ref"] == wire["request_ref"] for e in wire["evidence"] if e["domain"] in {"terr", "llim"})
    record(farm, "purpose_allocation", PURPOSE, {"amount": Decimal("249999.00")})
    assert case(farm, "terr")[0]["state"] == "not_run"
    assert case(farm, "llim")[0]["state"] == "ready"
    record(farm, "loan", loan, {"consummated_at": farm.clock.now() - timedelta(hours=1)})
    assert case(farm, "llim")[0]["state"] == "not_run"


def test_foreign_request_cannot_borrow_farm_evidence(farm):
    decision(farm)
    booked_operating(farm)
    foreign_app = create_row(farm, "application", by="u-officer")
    foreign_request = create_row(farm, "credit_request", by="u-officer", parents={"application_id": foreign_app})
    record(farm, "credit_request", foreign_request, {"requested_amount": Decimal("99000.00")})
    with pytest.raises(NotFound):
        snapshot(farm, APP, foreign_request, "examiner")
    foreign = snapshot(farm, foreign_app, foreign_request, "examiner")
    assert next(item for item in foreign["cases"] if item["domain"] == "brr")["state"] == "missing"
    for domain in ("elig", "terr", "llim"):
        assert next(item for item in foreign["cases"] if item["domain"] == domain)["state"] == "not_run"
    assert all(e["request_ref"] == foreign["request_ref"] for e in foreign["evidence"])


def test_two_requests_withhold_ambiguous_farm_scope(farm):
    decision(farm)
    booked_operating(farm)
    extra = create_row(farm, "credit_request", by="u-officer", parents={"application_id": APP})
    record(farm, "credit_request", extra, {"requested_amount": Decimal("99000.00")})
    selected = snapshot(farm, APP, REQUEST, "examiner")
    other = snapshot(farm, APP, extra, "examiner")
    assert next(c for c in selected["cases"] if c["domain"] == "brr")["case"]["requested_amount"] == Decimal(
        "250000.00"
    )
    assert next(c for c in other["cases"] if c["domain"] == "brr")["case"]["requested_amount"] == Decimal("99000.00")
    for wire in (selected, other):
        for domain in ("elig", "terr", "llim"):
            assert next(c for c in wire["cases"] if c["domain"] == domain)["state"] == "not_run"
        assert all(e["request_ref"] == wire["request_ref"] for e in wire["evidence"])
    assert selected["request_ref"] != other["request_ref"]


def test_brr_pinned_authorities_keep_eir_and_rate_review_separate():
    index = json.loads((Path(__file__).resolve().parents[2] / "suite_data/authorities/index.json").read_text())
    sources = {row["source"]["citation"]: row["source"] for row in index["records"] if row.get("source")}
    for citation, section in (("12 CFR 617.7100", "617.7100"), ("12 CFR 617.7200", "617.7200")):
        assert sources[citation]["issue_date"] == "2026-12-07"
        assert sources[citation]["url"].endswith("section=" + section)
    assert sources["12 CFR 617.7100"]["sha256"] != sources["12 CFR 617.7200"]["sha256"]

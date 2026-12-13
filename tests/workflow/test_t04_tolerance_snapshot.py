# ruff: noqa: F811
"""Disclosure snapshots identify the request and the fees actually disclosed."""

import json
from decimal import Decimal

import pytest

from los.services import disclosures
from los.workflow.events import events_of
from tests.services.test_disclosures import (  # noqa: F401
    APP,
    CR,
    METHOD,
    USER,
    app_rt,
    at,
    build_disclosure_test_application,
    key,
    loan_estimate_fixed_app,
    prepare_loan_estimate_fixed_app,
    put,
)  # noqa: F401


def _support_fixture_fee(rt, fee_id, *, shoppable=False, points=False):
    """Give this fictional fee documented classifications and reprice it."""
    from los.services import pricing

    amount = rt.store.get("fee", fee_id, "amount").value
    put(rt, "fee", fee_id, "paid_by", "applicant")
    put(rt, "fee", fee_id, "paid_to_category", "creditor" if points else "third_party")
    put(rt, "fee", fee_id, "disclosure_section", "f1" if points else "f3" if shoppable else "f2")
    if points:
        evidence = {
            "kind": "origination",
            "bona_fide": True,
            "best_information": True,
            "estimate_basis": "fictional points quote",
        }
        finance = {
            "cash_comparable_amount": "0",
            "required_for_credit": True,
            "real_estate_service": False,
            "prepaid": True,
        }
    else:
        evidence = {
            "kind": "service",
            "service": "Survey" if shoppable else "Credit report",
            "required": True,
            "may_shop": shoppable,
            "payee": "third_party",
            "bona_fide": True,
            "best_information": True,
            "estimate_basis": "fictional quote",
        }
        if shoppable:
            evidence.update(
                {
                    "list_delivered": False,
                    "selected_off_list": False,
                    "selected_by_consumer": True,
                    "no_list_evidence": "Fictional record says no list was provided.",
                }
            )
        finance = {"cash_comparable_amount": str(amount), "prepaid": True}
    put(rt, "fee", fee_id, "tolerance_evidence", evidence)
    put(rt, "fee", fee_id, "finance_charge_evidence", finance)
    pricing.derive_fee_flags(rt, fee_id, by=USER)
    for field, value in {
        "collateral_type": "dwelling_1_4",
        "residential_units": 1,
        "occupancy": "principal_residence",
        "has_structure": "Y",
    }.items():
        put(rt, "collateral", "COL1", field, value)
    put(rt, "collateral_link", "CL1", "lien_position", 1)
    if rt.conn.execute("SELECT 1 FROM purpose_allocation WHERE id = ?", ("T04-PURPOSE",)).fetchone() is None:
        key(rt, "purpose_allocation", "T04-PURPOSE", credit_request_id=CR)
    for field, value in {
        "use_of_proceeds": "purchase_dwelling",
        "amount": Decimal("1200"),
        "purpose_class": "personal_family_household",
        "property_improved_or_acquired": "COL1",
    }.items():
        put(rt, "purpose_allocation", "T04-PURPOSE", field, value)
    calculation = rt.store.get("pricing_terms", "PT1", "calculation_evidence").value
    calculation["fee_allocations"] = [
        {"fee_id": fee_id, "borrower_amount": str(amount), "financed": False, "prepaid": True}
    ]
    pricing.price(rt, CR, {"calculation_evidence": calculation}, by=USER)
    if points:
        from los.calc.apr import apr

        result = rt.store.get("pricing_terms", "PT1", "loan_calculation_result").value
        scheduled = [Decimal(row["principal_and_interest"]) for row in result["projected_periods"]]
        calculated = apr(Decimal(result["amount_financed"]), scheduled)
        rt.store.set(
            "pricing_terms",
            "PT1",
            "apr",
            calculated,
            source="system_derived",
            collected_by=USER,
            change_reason="Recalculated from the fictional T06 evidence.",
        )
    if points:
        from los.operations.loan_estimate import record_loan_estimate_evidence
        from los.operations.registry import Call

        record_loan_estimate_evidence(
            Call(
                rt,
                {"user_id": USER},
                {"application_id": APP, "credit_request_id": CR},
                body={"evidence_document_id": "DOC-LE", "fee_details": [{"fee_id": fee_id, "is_points": True}]},
            )
        )


@pytest.fixture
def historical_loan_estimate_app(rt):
    """Create dated fictional evidence before the historical notice dates."""
    from datetime import date

    rt.clock.set(at(2027, 1, 1))
    build_disclosure_test_application(rt)
    put(rt, "pricing_terms", "PT1", "rate_set_date", date(2026, 12, 1))
    return prepare_loan_estimate_fixed_app(rt)


def test_tolerance_loan_estimate_snapshot_is_request_scoped(loan_estimate_fixed_app):
    app_rt = loan_estimate_fixed_app
    key(app_rt, "fee", "fee1", credit_request_id=CR)
    put(app_rt, "fee", "fee1", "fee_type", "credit_report")
    put(app_rt, "fee", "fee1", "amount", Decimal("100.00"))
    app_rt.store.set("fee", "fee1", "tolerance_bucket", "zero", source="system_derived", collected_by=USER)
    _support_fixture_fee(app_rt, "fee1")
    ids = disclosures.send_loan_estimate(app_rt, APP, by=USER, method=METHOD)
    row = app_rt.conn.execute(
        "SELECT data_snapshot FROM communication WHERE communication_id = ?", (ids[0],)
    ).fetchone()
    snapshot = json.loads(row["data_snapshot"])
    assert snapshot["credit_request_id"] == CR
    assert snapshot["tolerance_charges"] == [{"fee_id": "fee1", "amount": "100.00", "bucket": "zero"}]


def test_tolerance_settlement_capture_rejects_sibling_fee(app_rt):
    from los.errors import FactError
    from los.services.trid_completion import record_tolerance_evidence

    key(app_rt, "document", "proof")
    key(app_rt, "credit_request", "other", application_id=APP)
    key(app_rt, "fee", "other-fee", credit_request_id="other")
    body = {
        "credit_request_id": CR,
        "evidence_document_id": "proof",
        "charges": [{"fee_id": "other-fee", "amount": "3.00", "obtained": True}],
        "estimated_specific_credits": "0",
        "estimated_general_credits": "0",
        "actual_specific_credits": "0",
        "actual_general_credits": "0",
        "prior_refund": "0",
        "settlement_final": True,
    }
    import pytest

    with pytest.raises(FactError):
        record_tolerance_evidence(app_rt, APP, body, by=USER)


def test_tolerance_preview_requires_complete_evidence(loan_estimate_fixed_app):
    app_rt = loan_estimate_fixed_app
    from los.services.tolerance import preview

    key(app_rt, "fee", "preview-fee", credit_request_id=CR)
    put(app_rt, "fee", "preview-fee", "fee_type", "credit_report")
    put(app_rt, "fee", "preview-fee", "amount", Decimal("100.00"))
    app_rt.store.set("fee", "preview-fee", "tolerance_bucket", "zero", source="system_derived", collected_by=USER)
    _support_fixture_fee(app_rt, "preview-fee")
    disclosures.send_loan_estimate(app_rt, APP, by=USER, method=METHOD)
    assert preview(app_rt, APP, CR) is None


def test_tolerance_preview_uses_request_scoped_evidence(loan_estimate_fixed_app):
    app_rt = loan_estimate_fixed_app
    from los.services.tolerance import preview
    from los.services.trid_completion import record_tolerance_evidence

    key(app_rt, "fee", "fee150", credit_request_id=CR)
    put(app_rt, "fee", "fee150", "fee_type", "credit_report")
    put(app_rt, "fee", "fee150", "amount", Decimal("100.00"))
    app_rt.store.set("fee", "fee150", "tolerance_bucket", "zero", source="system_derived", collected_by=USER)
    _support_fixture_fee(app_rt, "fee150")
    disclosures.send_loan_estimate(app_rt, APP, by=USER, method=METHOD)
    key(app_rt, "document", "settlement-proof")
    record_tolerance_evidence(
        app_rt,
        APP,
        {
            "credit_request_id": CR,
            "evidence_document_id": "settlement-proof",
            "charges": [{"fee_id": "fee150", "amount": "250.00", "obtained": True}],
            "estimated_specific_credits": "0",
            "estimated_general_credits": "0",
            "actual_specific_credits": "0",
            "actual_general_credits": "0",
            "prior_refund": "0",
            "settlement_final": True,
        },
        by=USER,
    )
    assert preview(app_rt, APP, CR).refund == Decimal("150.00")
    assert events_of(app_rt, APP, "EV-16") == []


def test_tolerance_cd_preview_reports_unknown_without_evidence(app_rt):
    from los.notices.content import n08_cd_data
    from los.notices.render import render

    rendered = render("N-08-CD", n08_cd_data(app_rt, APP, CR))
    assert "Tolerance refund: review needed" in rendered.text
    assert not events_of(app_rt, APP, "EV-16")


def test_tolerance_timely_documented_revision_changes_baseline(historical_loan_estimate_app):
    app_rt = historical_loan_estimate_app
    from los.services.tolerance import preview
    from los.services.trid_completion import record_tolerance_evidence, record_tolerance_revision
    from tests.services.test_disclosures import at

    key(app_rt, "fee", "revision-fee", credit_request_id=CR)
    put(app_rt, "fee", "revision-fee", "fee_type", "credit_report")
    put(app_rt, "fee", "revision-fee", "amount", Decimal("100.00"))
    app_rt.store.set("fee", "revision-fee", "tolerance_bucket", "zero", source="system_derived", collected_by=USER)
    _support_fixture_fee(app_rt, "revision-fee")
    app_rt.clock.set(at(2027, 2, 10))
    disclosures.send_loan_estimate(app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 2, 10))
    app_rt.clock.set(at(2027, 2, 15))
    put(app_rt, "fee", "revision-fee", "amount", Decimal("200.00"))
    _support_fixture_fee(app_rt, "revision-fee")
    app_rt.clock.set(at(2027, 2, 16))
    revised = disclosures.send_loan_estimate(
        app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 2, 16), revision_reason="New settlement information"
    )[0]
    app_rt.clock.set(at(2027, 3, 1))
    key(app_rt, "document", "revision-proof")
    key(app_rt, "document", "final-proof")
    record_tolerance_revision(
        app_rt,
        APP,
        {
            "credit_request_id": CR,
            "communication_id": revised,
            "evidence_document_id": "revision-proof",
            "reason": "changed_settlement",
            "circumstance_kind": "new_information",
            "change_description": "New survey information",
            "information_received_at": at(2027, 2, 15),
            "affected_charges": {"revision-fee": "100"},
        },
        by=USER,
    )
    record_tolerance_evidence(
        app_rt,
        APP,
        {
            "credit_request_id": CR,
            "evidence_document_id": "final-proof",
            "charges": [{"fee_id": "revision-fee", "amount": "200", "obtained": True}],
            "estimated_specific_credits": "0",
            "estimated_general_credits": "0",
            "actual_specific_credits": "0",
            "actual_general_credits": "0",
            "prior_refund": "0",
            "settlement_final": True,
        },
        by=USER,
    )
    assert preview(app_rt, APP, CR).refund == Decimal("0")


def test_tolerance_two_changes_cross_threshold_on_sufficient_information(historical_loan_estimate_app):
    app_rt = historical_loan_estimate_app
    from los.services.tolerance import preview
    from los.services.trid_completion import record_tolerance_evidence, record_tolerance_revision
    from tests.services.test_disclosures import at

    key(app_rt, "fee", "group-fee", credit_request_id=CR)
    put(app_rt, "fee", "group-fee", "fee_type", "survey")
    put(app_rt, "fee", "group-fee", "amount", Decimal("1000.00"))
    app_rt.store.set(
        "fee", "group-fee", "tolerance_bucket", "ten_percent_aggregate", source="system_derived", collected_by=USER
    )
    _support_fixture_fee(app_rt, "group-fee", shoppable=True)
    app_rt.clock.set(at(2027, 1, 15))
    disclosures.send_loan_estimate(app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 1, 15))
    app_rt.clock.set(at(2027, 2, 1))
    put(app_rt, "fee", "group-fee", "amount", Decimal("1110.00"))
    _support_fixture_fee(app_rt, "group-fee", shoppable=True)
    app_rt.clock.set(at(2027, 2, 4))
    notice = disclosures.send_loan_estimate(
        app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 2, 4), revision_reason="New settlement information"
    )[0]
    app_rt.clock.set(at(2027, 3, 1))
    for document in ("change-one", "change-two", "final"):
        key(app_rt, "document", document)
    for document, known, amount in (("change-one", at(2027, 1, 20), "50"), ("change-two", at(2027, 2, 1), "60")):
        record_tolerance_revision(
            app_rt,
            APP,
            {
                "credit_request_id": CR,
                "communication_id": notice,
                "evidence_document_id": document,
                "reason": "changed_settlement",
                "circumstance_kind": "new_information",
                "change_description": "Documented settlement change",
                "information_received_at": known,
                "affected_charges": {"group-fee": amount},
            },
            by=USER,
        )
    record_tolerance_evidence(
        app_rt,
        APP,
        {
            "credit_request_id": CR,
            "evidence_document_id": "final",
            "charges": [{"fee_id": "group-fee", "amount": "1221", "obtained": True}],
            "estimated_specific_credits": "0",
            "estimated_general_credits": "0",
            "actual_specific_credits": "0",
            "actual_general_credits": "0",
            "prior_refund": "0",
            "settlement_final": True,
        },
        by=USER,
    )
    assert preview(app_rt, APP, CR).refund == Decimal("0")


def test_tolerance_new_final_charge_has_zero_estimate(loan_estimate_fixed_app):
    app_rt = loan_estimate_fixed_app
    from los.services.tolerance import preview
    from los.services.trid_completion import record_tolerance_evidence

    key(app_rt, "fee", "group", credit_request_id=CR)
    put(app_rt, "fee", "group", "fee_type", "survey")
    put(app_rt, "fee", "group", "amount", Decimal("1000.00"))
    app_rt.store.set(
        "fee", "group", "tolerance_bucket", "ten_percent_aggregate", source="system_derived", collected_by=USER
    )
    _support_fixture_fee(app_rt, "group", shoppable=True)
    disclosures.send_loan_estimate(app_rt, APP, by=USER, method=METHOD)
    key(app_rt, "fee", "new-notary", credit_request_id=CR)
    put(app_rt, "fee", "new-notary", "fee_type", "credit_report")
    put(app_rt, "fee", "new-notary", "amount", Decimal("10.00"))
    put(
        app_rt,
        "fee",
        "new-notary",
        "tolerance_evidence",
        {"kind": "recording", "bona_fide": True, "best_information": True, "estimate_basis": "invoice"},
    )
    app_rt.store.set(
        "fee", "new-notary", "tolerance_bucket", "ten_percent_aggregate", source="system_derived", collected_by=USER
    )
    key(app_rt, "document", "final-notary")
    record_tolerance_evidence(
        app_rt,
        APP,
        {
            "credit_request_id": CR,
            "evidence_document_id": "final-notary",
            "charges": [
                {"fee_id": "group", "amount": "1000", "obtained": True},
                {"fee_id": "new-notary", "amount": "10", "obtained": True},
            ],
            "estimated_specific_credits": "0",
            "estimated_general_credits": "0",
            "actual_specific_credits": "0",
            "actual_general_credits": "0",
            "prior_refund": "0",
            "settlement_final": True,
        },
        by=USER,
    )
    assert preview(app_rt, APP, CR).refund == Decimal("0")


def test_tolerance_earlier_legacy_disclosure_blocks_new_baseline(historical_loan_estimate_app):
    app_rt = historical_loan_estimate_app
    from los.services.tolerance import preview
    from los.services.trid_completion import record_tolerance_evidence
    from tests.services.test_disclosures import at

    app_rt.clock.set(at(2027, 2, 10))
    _tolerance_sent_disclosure(app_rt, "legacy-unscoped", at(2027, 2, 10), {}, "Historical summary")
    app_rt.clock.set(at(2027, 2, 16))
    disclosures.send_loan_estimate(app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 2, 16))
    app_rt.clock.set(at(2027, 3, 1))
    key(app_rt, "document", "final-legacy")
    record_tolerance_evidence(
        app_rt,
        APP,
        {
            "credit_request_id": CR,
            "evidence_document_id": "final-legacy",
            "charges": [],
            "estimated_specific_credits": "0",
            "estimated_general_credits": "0",
            "actual_specific_credits": "0",
            "actual_general_credits": "0",
            "prior_refund": "0",
            "settlement_final": True,
        },
        by=USER,
    )
    assert preview(app_rt, APP, CR) is None


def test_tolerance_initial_cd_can_establish_changed_baseline(historical_loan_estimate_app):
    app_rt = historical_loan_estimate_app
    from los.services.tolerance import preview
    from los.services.trid_completion import record_tolerance_evidence, record_tolerance_revision
    from tests.services.test_disclosures import at

    key(app_rt, "fee", "cd-fee", credit_request_id=CR)
    put(app_rt, "fee", "cd-fee", "fee_type", "credit_report")
    put(app_rt, "fee", "cd-fee", "amount", Decimal("100"))
    app_rt.store.set("fee", "cd-fee", "tolerance_bucket", "zero", source="system_derived", collected_by=USER)
    _support_fixture_fee(app_rt, "cd-fee")
    app_rt.clock.set(at(2027, 2, 10))
    disclosures.send_loan_estimate(app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 2, 10))
    app_rt.clock.set(at(2027, 3, 1))
    put(app_rt, "fee", "cd-fee", "amount", Decimal("200"))
    notice = disclosures.send_closing_disclosure(app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 2, 19))[0]
    key(app_rt, "document", "cd-change")
    key(app_rt, "document", "cd-final")
    record_tolerance_revision(
        app_rt,
        APP,
        {
            "credit_request_id": CR,
            "communication_id": notice,
            "evidence_document_id": "cd-change",
            "reason": "changed_settlement",
            "circumstance_kind": "new_information",
            "change_description": "New property information",
            "information_received_at": at(2027, 2, 18),
            "affected_charges": {"cd-fee": "100"},
        },
        by=USER,
    )
    record_tolerance_evidence(
        app_rt,
        APP,
        {
            "credit_request_id": CR,
            "evidence_document_id": "cd-final",
            "charges": [{"fee_id": "cd-fee", "amount": "200", "obtained": True}],
            "estimated_specific_credits": "0",
            "estimated_general_credits": "0",
            "actual_specific_credits": "0",
            "actual_general_credits": "0",
            "prior_refund": "0",
            "settlement_final": True,
        },
        by=USER,
    )
    assert preview(app_rt, APP, CR).refund == Decimal("0")


def test_tolerance_expiration_uses_actual_scoped_intent_and_offer_period(historical_loan_estimate_app):
    app_rt = historical_loan_estimate_app
    from los.services.tolerance import preview
    from los.services.trid_completion import record_tolerance_evidence, record_tolerance_revision
    from los.workflow.events import record_event
    from tests.services.test_disclosures import at

    key(app_rt, "fee", "expiry-fee", credit_request_id=CR)
    put(app_rt, "fee", "expiry-fee", "fee_type", "credit_report")
    put(app_rt, "fee", "expiry-fee", "amount", Decimal("100"))
    app_rt.store.set("fee", "expiry-fee", "tolerance_bucket", "zero", source="system_derived", collected_by=USER)
    _support_fixture_fee(app_rt, "expiry-fee")
    from los.operations.loan_estimate import record_loan_estimate_evidence
    from los.operations.registry import Call

    path = {"application_id": APP, "credit_request_id": CR}
    record_loan_estimate_evidence(
        Call(
            app_rt,
            {"user_id": USER},
            path,
            body={
                "evidence_document_id": "DOC-LE",
                "rate_locked": False,
                "cost_offer_expires_at": at(2027, 2, 17),
            },
        )
    )
    app_rt.clock.set(at(2027, 2, 1))
    original = disclosures.send_loan_estimate(app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 2, 1))[0]
    app_rt.clock.set(at(2027, 2, 18))
    intent = record_event(
        app_rt,
        APP,
        "EV-06",
        by=USER,
        occurred_at=at(2027, 2, 18),
        payload={"credit_request_id": CR, "method": "written", "who": "P1"},
    )
    put(app_rt, "fee", "expiry-fee", "amount", Decimal("200"))
    _support_fixture_fee(app_rt, "expiry-fee")
    record_loan_estimate_evidence(
        Call(
            app_rt,
            {"user_id": USER},
            path,
            body={
                "evidence_document_id": "DOC-LE",
                "rate_locked": False,
                "cost_offer_expires_at": at(2027, 3, 15),
            },
        )
    )
    app_rt.clock.set(at(2027, 2, 19))
    revised = disclosures.send_loan_estimate(
        app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 2, 19), revision_reason="Offer period ended"
    )[0]
    app_rt.clock.set(at(2027, 3, 1))
    for document in ("expiry-cause", "offer-period", "expiry-final"):
        key(app_rt, "document", document)
    body = {
        "credit_request_id": CR,
        "communication_id": revised,
        "evidence_document_id": "expiry-cause",
        "reason": "expiration",
        "circumstance_kind": "intent_after_offer_period",
        "change_description": "Offer expired",
        "information_received_at": at(2027, 2, 18),
        "affected_charges": {"expiry-fee": "100"},
        "reason_details": {
            "original_communication_id": original,
            "intent_event_id": intent.event_id,
            "offer_expires_on": "2027-02-17",
            "offer_period_evidence_document_id": "offer-period",
        },
    }
    import pytest

    from los.errors import FactError

    with pytest.raises(FactError):
        record_tolerance_revision(
            app_rt,
            APP,
            {**body, "reason_details": {**body["reason_details"], "offer_expires_on": "2027-02-20"}},
            by=USER,
        )
    record_tolerance_revision(app_rt, APP, body, by=USER)
    record_tolerance_evidence(
        app_rt,
        APP,
        {
            "credit_request_id": CR,
            "evidence_document_id": "expiry-final",
            "charges": [{"fee_id": "expiry-fee", "amount": "200", "obtained": True}],
            "estimated_specific_credits": "0",
            "estimated_general_credits": "0",
            "actual_specific_credits": "0",
            "actual_general_credits": "0",
            "prior_refund": "0",
            "settlement_final": True,
        },
        by=USER,
    )
    assert preview(app_rt, APP, CR).refund == Decimal("0")


def test_tolerance_rate_lock_needs_unlocked_estimate_and_documented_lock(historical_loan_estimate_app):
    app_rt = historical_loan_estimate_app
    from los.services.tolerance import preview
    from los.services.trid_completion import record_tolerance_evidence, record_tolerance_revision
    from tests.services.test_disclosures import at

    key(app_rt, "fee", "points", credit_request_id=CR)
    put(app_rt, "fee", "points", "fee_type", "origination")
    put(app_rt, "fee", "points", "amount", Decimal("100"))
    app_rt.store.set("fee", "points", "tolerance_bucket", "zero", source="system_derived", collected_by=USER)
    _support_fixture_fee(app_rt, "points", points=True)
    app_rt.clock.set(at(2027, 2, 10))
    original = disclosures.send_loan_estimate(app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 2, 10))[0]
    app_rt.clock.set(at(2027, 2, 18))
    put(app_rt, "fee", "points", "amount", Decimal("200"))
    _support_fixture_fee(app_rt, "points", points=True)
    for document in ("lock-change", "lock-proof", "lock-final"):
        key(app_rt, "document", document)
    from los.operations.loan_estimate import record_loan_estimate_evidence
    from los.operations.registry import Call

    record_loan_estimate_evidence(
        Call(
            app_rt,
            {"user_id": USER},
            {"application_id": APP, "credit_request_id": CR},
            body={
                "evidence_document_id": "lock-proof",
                "rate_locked": True,
                "rate_lock_expires_at": at(2027, 3, 15),
                "cost_offer_expires_at": at(2027, 3, 15),
            },
        )
    )
    app_rt.clock.set(at(2027, 2, 19))
    revised = disclosures.send_loan_estimate(
        app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 2, 19), revision_reason="Rate locked"
    )[0]
    app_rt.clock.set(at(2027, 3, 1))
    record_tolerance_revision(
        app_rt,
        APP,
        {
            "credit_request_id": CR,
            "communication_id": revised,
            "evidence_document_id": "lock-change",
            "reason": "rate_lock",
            "circumstance_kind": "points_changed",
            "change_description": "Points changed when the rate locked",
            "information_received_at": at(2027, 2, 18),
            "affected_charges": {"points": "100"},
            "reason_details": {
                "original_communication_id": original,
                "lock_occurred_at": at(2027, 2, 18).isoformat(),
                "lock_evidence_document_id": "lock-proof",
                "rate_dependent_charge_ids": ["points"],
            },
        },
        by=USER,
    )
    record_tolerance_evidence(
        app_rt,
        APP,
        {
            "credit_request_id": CR,
            "evidence_document_id": "lock-final",
            "charges": [{"fee_id": "points", "amount": "200", "obtained": True}],
            "estimated_specific_credits": "0",
            "estimated_general_credits": "0",
            "actual_specific_credits": "0",
            "actual_general_credits": "0",
            "prior_refund": "0",
            "settlement_final": True,
        },
        by=USER,
    )
    assert preview(app_rt, APP, CR).refund == Decimal("0")


def test_tolerance_rate_lock_lower_points_replaces_original_baseline(historical_loan_estimate_app):
    app_rt = historical_loan_estimate_app
    from los.services.tolerance import preview
    from los.services.trid_completion import record_tolerance_evidence, record_tolerance_revision
    from tests.services.test_disclosures import at

    key(app_rt, "fee", "points", credit_request_id=CR)
    put(app_rt, "fee", "points", "fee_type", "origination")
    put(app_rt, "fee", "points", "amount", Decimal("200"))
    app_rt.store.set("fee", "points", "tolerance_bucket", "zero", source="system_derived", collected_by=USER)
    _support_fixture_fee(app_rt, "points", points=True)
    app_rt.clock.set(at(2027, 2, 10))
    original = disclosures.send_loan_estimate(app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 2, 10))[0]
    app_rt.clock.set(at(2027, 2, 18))
    put(app_rt, "fee", "points", "amount", Decimal("100"))
    _support_fixture_fee(app_rt, "points", points=True)
    for document in ("lock-change", "lock-proof", "lock-final"):
        key(app_rt, "document", document)
    from los.operations.loan_estimate import record_loan_estimate_evidence
    from los.operations.registry import Call

    record_loan_estimate_evidence(
        Call(
            app_rt,
            {"user_id": USER},
            {"application_id": APP, "credit_request_id": CR},
            body={
                "evidence_document_id": "lock-proof",
                "rate_locked": True,
                "rate_lock_expires_at": at(2027, 3, 15),
                "cost_offer_expires_at": at(2027, 3, 15),
            },
        )
    )
    app_rt.clock.set(at(2027, 2, 19))
    revised = disclosures.send_loan_estimate(
        app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 2, 19), revision_reason="Rate locked"
    )[0]
    app_rt.clock.set(at(2027, 3, 1))
    revision = {
        "credit_request_id": CR,
        "communication_id": revised,
        "evidence_document_id": "lock-change",
        "reason": "rate_lock",
        "circumstance_kind": "points_changed",
        "change_description": "Points changed when the rate locked",
        "information_received_at": at(2027, 2, 18),
        "affected_charges": {"points": "-100"},
        "reason_details": {
            "original_communication_id": original,
            "lock_occurred_at": at(2027, 2, 18).isoformat(),
            "lock_evidence_document_id": "lock-proof",
            "rate_dependent_charge_ids": ["points"],
        },
    }
    from los.errors import FactError

    with pytest.raises(FactError, match="exact points decrease"):
        record_tolerance_revision(app_rt, APP, {**revision, "affected_charges": {"points": "-90"}}, by=USER)
    original_snapshot = app_rt.conn.execute(
        "SELECT data_snapshot FROM communication WHERE communication_id = ?", (revised,)
    ).fetchone()[0]
    for mutate in ("unlocked", "invalid_expiry", "expired_lock", "wrong_amount"):
        snapshot = json.loads(original_snapshot)
        if mutate == "unlocked":
            snapshot["rate_lock_expiry"] = "no rate lock"
        elif mutate == "invalid_expiry":
            snapshot["rate_lock_expiry"] = "invalid"
        elif mutate == "expired_lock":
            snapshot["rate_lock_expiry"] = at(2027, 2, 18).isoformat()
        else:
            snapshot["tolerance_charges"][0]["amount"] = "120"
        app_rt.conn.execute("SAVEPOINT invalid_disclosure")
        _tolerance_sent_disclosure(app_rt, "bad-revision", at(2027, 2, 19), snapshot, "Fictional invalid revision")
        with pytest.raises(FactError, match="exact points decrease"):
            record_tolerance_revision(app_rt, APP, {**revision, "communication_id": "bad-revision"}, by=USER)
        app_rt.conn.execute("ROLLBACK TO invalid_disclosure")
        app_rt.conn.execute("RELEASE invalid_disclosure")
    record_tolerance_revision(app_rt, APP, revision, by=USER)
    record_tolerance_evidence(
        app_rt,
        APP,
        {
            "credit_request_id": CR,
            "evidence_document_id": "lock-final",
            "charges": [{"fee_id": "points", "amount": "150", "obtained": True}],
            "estimated_specific_credits": "0",
            "estimated_general_credits": "0",
            "actual_specific_credits": "0",
            "actual_general_credits": "0",
            "prior_refund": "0",
            "settlement_final": True,
        },
        by=USER,
    )
    assert preview(app_rt, APP, CR).refund == Decimal("50")


def test_tolerance_credits_without_original_disclosure_fields_need_review(loan_estimate_fixed_app):
    app_rt = loan_estimate_fixed_app
    from los.services.tolerance import preview
    from los.services.trid_completion import record_tolerance_evidence

    disclosures.send_loan_estimate(app_rt, APP, by=USER, method=METHOD)
    key(app_rt, "document", "credit-proof")
    record_tolerance_evidence(
        app_rt,
        APP,
        {
            "credit_request_id": CR,
            "evidence_document_id": "credit-proof",
            "charges": [],
            "estimated_specific_credits": "500",
            "estimated_general_credits": "250",
            "actual_specific_credits": "400",
            "actual_general_credits": "100",
            "prior_refund": "0",
            "settlement_final": True,
        },
        by=USER,
    )
    assert preview(app_rt, APP, CR) is None


def test_tolerance_current_le_has_no_construction_reservation(historical_loan_estimate_app):
    app_rt = historical_loan_estimate_app
    import pytest

    from los.errors import FactError
    from los.services.trid_completion import record_tolerance_revision
    from tests.services.test_disclosures import at

    app_rt.clock.set(at(2027, 2, 10))
    original = disclosures.send_loan_estimate(app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 2, 10))[0]
    key(app_rt, "document", "construction-proof")
    with pytest.raises(FactError, match="construction"):
        record_tolerance_revision(
            app_rt,
            APP,
            {
                "credit_request_id": CR,
                "communication_id": original,
                "evidence_document_id": "construction-proof",
                "reason": "construction_delay",
                "circumstance_kind": "construction_delay",
                "reason_details": {
                    "original_communication_id": original,
                    "permit_status": "not_issued",
                    "permit_issued_on": None,
                    "permit_evidence_document_id": "construction-proof",
                },
                "change_description": "Delay",
                "information_received_at": at(2027, 2, 10),
                "affected_charges": {"fee": "100"},
            },
            by=USER,
        )


def test_tolerance_full_prior_refund_preserves_corrected_disclosure_review(historical_loan_estimate_app):
    app_rt = historical_loan_estimate_app
    from los.services.tolerance import preview
    from los.services.trid_completion import record_tolerance_evidence
    from tests.services.test_disclosures import at

    key(app_rt, "fee", "refunded-fee", credit_request_id=CR)
    put(app_rt, "fee", "refunded-fee", "fee_type", "credit_report")
    put(app_rt, "fee", "refunded-fee", "amount", Decimal("100"))
    app_rt.store.set("fee", "refunded-fee", "tolerance_bucket", "zero", source="system_derived", collected_by=USER)
    _support_fixture_fee(app_rt, "refunded-fee")
    app_rt.clock.set(at(2027, 2, 10))
    disclosures.send_loan_estimate(app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 2, 10))
    app_rt.clock.set(at(2027, 3, 1))
    key(app_rt, "document", "final-refunded")
    key(app_rt, "document", "earlier-refund")
    record_tolerance_evidence(
        app_rt,
        APP,
        {
            "credit_request_id": CR,
            "evidence_document_id": "final-refunded",
            "charges": [{"fee_id": "refunded-fee", "amount": "250", "obtained": True}],
            "estimated_specific_credits": "0",
            "estimated_general_credits": "0",
            "actual_specific_credits": "0",
            "actual_general_credits": "0",
            "prior_refund": "150",
            "prior_refund_document_id": "earlier-refund",
            "prior_refund_occurred_at": at(2027, 2, 25),
            "prior_refund_reflected_in_final": False,
            "settlement_final": True,
        },
        by=USER,
    )
    assert preview(app_rt, APP, CR) is None


def _tolerance_sent_disclosure(rt, identifier, sent, snapshot, content, kind="N-08-LE"):
    import hashlib

    rt.conn.execute(
        "INSERT INTO communication (communication_id, application_id, template_id, template_version, "
        "recipient_party_id, is_copy, method, sent_at, content, content_sha256, data_snapshot, created_at, created_by) "
        "VALUES (?, ?, ?, 'test', 'P1', 0, 'in_person', ?, ?, ?, ?, ?, ?)",
        (
            identifier,
            APP,
            kind,
            sent.isoformat(),
            content,
            hashlib.sha256(content.encode()).hexdigest(),
            json.dumps(snapshot),
            rt.clock.now().isoformat(),
            USER,
        ),
    )
    from los.workflow.events import record_event

    record_event(
        rt,
        APP,
        "EV-05" if kind == "N-08-LE" else "notice_sent:N-08-CD",
        by=USER,
        occurred_at=sent,
        payload={"communication_ids": [identifier]},
    )


def test_tolerance_construction_uses_original_printed_reservation(app_rt):
    from los.services.tolerance import preview
    from los.services.trid_completion import record_tolerance_evidence, record_tolerance_revision
    from tests.services.test_disclosures import at

    key(app_rt, "fee", "construction-fee", credit_request_id=CR)
    put(app_rt, "fee", "construction-fee", "fee_type", "origination")
    put(app_rt, "fee", "construction-fee", "amount", Decimal("100"))
    put(app_rt, "credit_request", CR, "initial_construction_of_dwelling", True)
    app_rt.store.set("fee", "construction-fee", "tolerance_bucket", "zero", source="system_derived", collected_by=USER)
    reservation = "We may issue revised disclosures at any time prior to 60 days before consummation."
    baseline = {
        "credit_request_id": CR,
        "tolerance_charges": [{"fee_id": "construction-fee", "bucket": "zero", "amount": "100"}],
        "construction_reservation": reservation,
        "construction_expected_settlement_on": "2027-04-01",
    }
    revised = {
        "credit_request_id": CR,
        "tolerance_charges": [{"fee_id": "construction-fee", "bucket": "zero", "amount": "200"}],
    }
    _tolerance_sent_disclosure(app_rt, "construction-original", at(2026, 11, 2), baseline, reservation + " 2027-04-01")
    _tolerance_sent_disclosure(
        app_rt, "construction-revised", at(2026, 12, 1), revised, "Revised construction cost 200"
    )
    for document in ("construction-change", "construction-permit", "construction-final"):
        key(app_rt, "document", document)
    record_tolerance_revision(
        app_rt,
        APP,
        {
            "credit_request_id": CR,
            "communication_id": "construction-revised",
            "evidence_document_id": "construction-change",
            "reason": "construction_delay",
            "circumstance_kind": "construction_delay",
            "change_description": "Documented construction delay",
            "information_received_at": at(2026, 11, 30),
            "affected_charges": {"construction-fee": "100"},
            "reason_details": {
                "original_communication_id": "construction-original",
                "permit_status": "not_issued",
                "permit_issued_on": None,
                "permit_evidence_document_id": "construction-permit",
            },
        },
        by=USER,
    )
    record_tolerance_evidence(
        app_rt,
        APP,
        {
            "credit_request_id": CR,
            "evidence_document_id": "construction-final",
            "charges": [{"fee_id": "construction-fee", "amount": "200", "obtained": True}],
            "estimated_specific_credits": "0",
            "estimated_general_credits": "0",
            "actual_specific_credits": "0",
            "actual_general_credits": "0",
            "prior_refund": "0",
            "settlement_final": True,
        },
        by=USER,
    )
    assert preview(app_rt, APP, CR).refund == Decimal("0")


def test_tolerance_rate_lock_credit_revision_uses_both_disclosures(app_rt):
    from los.services.tolerance import preview
    from los.services.trid_completion import record_tolerance_evidence, record_tolerance_revision
    from tests.services.test_disclosures import at

    original = {
        "credit_request_id": CR,
        "tolerance_charges": [],
        "rate_lock_expiry": "no rate lock",
        "specific_lender_credits": "500",
        "general_lender_credits": "250",
    }
    revised = {
        "credit_request_id": CR,
        "tolerance_charges": [],
        "specific_lender_credits": "400",
        "general_lender_credits": "100",
    }
    _tolerance_sent_disclosure(
        app_rt,
        "credit-original",
        at(2027, 2, 10),
        original,
        "Specific lender credits: 500\nGeneral lender credits: 250",
    )
    _tolerance_sent_disclosure(
        app_rt, "credit-revised", at(2027, 2, 19), revised, "Specific lender credits: 400\nGeneral lender credits: 100"
    )
    for document in ("credit-change", "credit-lock", "credit-final"):
        key(app_rt, "document", document)
    record_tolerance_revision(
        app_rt,
        APP,
        {
            "credit_request_id": CR,
            "communication_id": "credit-revised",
            "evidence_document_id": "credit-change",
            "reason": "rate_lock",
            "circumstance_kind": "credits_changed",
            "change_description": "Credits changed at rate lock",
            "information_received_at": at(2027, 2, 18),
            "affected_charges": {},
            "reason_details": {
                "original_communication_id": "credit-original",
                "lock_occurred_at": at(2027, 2, 18).isoformat(),
                "lock_evidence_document_id": "credit-lock",
                "rate_dependent_charge_ids": [],
                "rate_dependent_credits": True,
            },
        },
        by=USER,
    )
    record_tolerance_evidence(
        app_rt,
        APP,
        {
            "credit_request_id": CR,
            "evidence_document_id": "credit-final",
            "charges": [],
            "estimated_specific_credits": "500",
            "estimated_general_credits": "250",
            "actual_specific_credits": "400",
            "actual_general_credits": "100",
            "prior_refund": "0",
            "settlement_final": True,
        },
        by=USER,
    )
    assert preview(app_rt, APP, CR).refund == Decimal("0")


def test_tolerance_rate_lock_increased_credit_uses_revised_baseline(app_rt):
    from los.services.tolerance import preview
    from los.services.trid_completion import record_tolerance_evidence, record_tolerance_revision
    from tests.services.test_disclosures import at

    original = {
        "credit_request_id": CR,
        "tolerance_charges": [],
        "rate_lock_expiry": "no rate lock",
        "specific_lender_credits": "500",
        "general_lender_credits": "250",
    }
    revised = {
        "credit_request_id": CR,
        "tolerance_charges": [],
        "specific_lender_credits": "600",
        "general_lender_credits": "300",
    }
    _tolerance_sent_disclosure(
        app_rt,
        "credit-original",
        at(2027, 2, 10),
        original,
        "Specific lender credits: 500\nGeneral lender credits: 250",
    )
    _tolerance_sent_disclosure(
        app_rt, "credit-revised", at(2027, 2, 19), revised, "Specific lender credits: 600\nGeneral lender credits: 300"
    )
    for document in ("credit-change", "credit-lock", "credit-final"):
        key(app_rt, "document", document)
    record_tolerance_revision(
        app_rt,
        APP,
        {
            "credit_request_id": CR,
            "communication_id": "credit-revised",
            "evidence_document_id": "credit-change",
            "reason": "rate_lock",
            "circumstance_kind": "credits_changed",
            "change_description": "Credits changed at rate lock",
            "information_received_at": at(2027, 2, 18),
            "affected_charges": {},
            "reason_details": {
                "original_communication_id": "credit-original",
                "lock_occurred_at": at(2027, 2, 18).isoformat(),
                "lock_evidence_document_id": "credit-lock",
                "rate_dependent_charge_ids": [],
                "rate_dependent_credits": True,
            },
        },
        by=USER,
    )
    record_tolerance_evidence(
        app_rt,
        APP,
        {
            "credit_request_id": CR,
            "evidence_document_id": "credit-final",
            "charges": [],
            "estimated_specific_credits": "500",
            "estimated_general_credits": "250",
            "actual_specific_credits": "500",
            "actual_general_credits": "300",
            "prior_refund": "0",
            "settlement_final": True,
        },
        by=USER,
    )
    assert preview(app_rt, APP, CR).refund == Decimal("100")


def test_tolerance_unscoped_historical_notice_does_not_become_a_revision(historical_loan_estimate_app):
    from los.errors import FactError

    rt = historical_loan_estimate_app
    rt.clock.set(at(2027, 2, 10))
    _tolerance_sent_disclosure(rt, "unscoped-historical", at(2027, 2, 10), {}, "Historical summary")
    rt.clock.set(at(2027, 2, 16))
    with pytest.raises(FactError, match="unscoped.*revision"):
        disclosures.send_loan_estimate(
            rt, APP, by=USER, method=METHOD, sent_at=at(2027, 2, 16), revision_reason="Prior estimate changed"
        )
    identifier = disclosures.send_loan_estimate(rt, APP, by=USER, method=METHOD, sent_at=at(2027, 2, 16))[0]
    row = rt.conn.execute(
        "SELECT data_snapshot FROM communication WHERE communication_id = ?", (identifier,)
    ).fetchone()
    snapshot = json.loads(row["data_snapshot"])
    assert snapshot["historical_baseline_review"] is True
    assert "revision" not in snapshot


def test_tolerance_preview_removes_unperformed_service_from_group(app_rt):
    from los.services.tolerance import preview
    from los.services.trid_completion import record_tolerance_evidence

    for fee, amount in (("unperformed-survey", "100"), ("performed-survey", "900")):
        key(app_rt, "fee", fee, credit_request_id=CR)
        put(app_rt, "fee", fee, "fee_type", "survey")
        put(app_rt, "fee", fee, "amount", Decimal(amount))
        app_rt.store.set(
            "fee", fee, "tolerance_bucket", "ten_percent_aggregate", source="system_derived", collected_by=USER
        )
    _tolerance_sent_disclosure(
        app_rt,
        "group-initial",
        at(2027, 2, 10),
        {
            "credit_request_id": CR,
            "tolerance_charges": [
                {"fee_id": "unperformed-survey", "bucket": "ten_percent_aggregate", "amount": "100"},
                {"fee_id": "performed-survey", "bucket": "ten_percent_aggregate", "amount": "900"},
            ],
        },
        "Fictional initial group estimates",
    )
    key(app_rt, "document", "group-final")
    record_tolerance_evidence(
        app_rt,
        APP,
        {
            "credit_request_id": CR,
            "evidence_document_id": "group-final",
            "charges": [
                {"fee_id": "unperformed-survey", "amount": "0", "obtained": False},
                {"fee_id": "performed-survey", "amount": "1000", "obtained": True},
            ],
            "estimated_specific_credits": "0",
            "estimated_general_credits": "0",
            "actual_specific_credits": "0",
            "actual_general_credits": "0",
            "prior_refund": "0",
            "settlement_final": True,
        },
        by=USER,
    )
    result = preview(app_rt, APP, CR)
    assert result.group_excess == Decimal("10")
    assert result.refund == Decimal("10")


def test_trid_multiple_corrected_receipts_keep_each_wait_and_communication(app_rt):
    from datetime import date

    from los.deadlines.trid import corrected_disclosure_wait
    from los.notices.send import record_receipt
    from tests.services.test_t09_corrected_closing_disclosure_receipt import store_sent_disclosure

    store_sent_disclosure(app_rt, "ORIGINAL-CD", at(2027, 2, 22))
    previous = "ORIGINAL-CD"
    for identifier, day, required in (("CHANGE-1", 24, True), ("CHANGE-2", 25, False), ("CHANGE-3", 26, True)):
        store_sent_disclosure(
            app_rt,
            identifier,
            at(2027, 2, day),
            {"previous_communication_id": previous, "new_wait_required": required},
        )
        record_receipt(app_rt, identifier, at(2027, 2, day), "actual", by=USER, note="Fictional receipt")
        previous = identifier
    waits = events_of(app_rt, APP, "corrected_cd_received")
    assert [event.payload["communication_id"] for event in waits] == ["CHANGE-1", "CHANGE-3"]
    assert [corrected_disclosure_wait(app_rt, APP, None, event).due_at for event in waits] == [
        date(2027, 2, 27),
        date(2027, 3, 2),
    ]

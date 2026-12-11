# ruff: noqa: F811
"""Disclosure snapshots identify the request and the fees actually disclosed."""

import json
from decimal import Decimal

from los.services import disclosures
from los.workflow.events import events_of
from tests.services.test_disclosures import APP, CR, METHOD, USER, app_rt, key, put  # noqa: F401


def test_tolerance_loan_estimate_snapshot_is_request_scoped(app_rt):
    key(app_rt, "fee", "fee1", credit_request_id=CR)
    put(app_rt, "fee", "fee1", "fee_type", "credit_report")
    put(app_rt, "fee", "fee1", "amount", Decimal("100.00"))
    app_rt.store.set("fee", "fee1", "tolerance_bucket", "zero", source="system_derived", collected_by=USER)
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


def test_tolerance_preview_requires_complete_evidence(app_rt):
    from los.services.tolerance import preview

    key(app_rt, "fee", "preview-fee", credit_request_id=CR)
    put(app_rt, "fee", "preview-fee", "fee_type", "credit_report")
    put(app_rt, "fee", "preview-fee", "amount", Decimal("100.00"))
    app_rt.store.set("fee", "preview-fee", "tolerance_bucket", "zero", source="system_derived", collected_by=USER)
    disclosures.send_loan_estimate(app_rt, APP, by=USER, method=METHOD)
    assert preview(app_rt, APP, CR) is None


def test_tolerance_preview_uses_request_scoped_evidence(app_rt):
    from los.services.tolerance import preview
    from los.services.trid_completion import record_tolerance_evidence

    key(app_rt, "fee", "fee150", credit_request_id=CR)
    put(app_rt, "fee", "fee150", "fee_type", "credit_report")
    put(app_rt, "fee", "fee150", "amount", Decimal("100.00"))
    app_rt.store.set("fee", "fee150", "tolerance_bucket", "zero", source="system_derived", collected_by=USER)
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


def test_tolerance_timely_documented_revision_changes_baseline(app_rt):
    from los.services.tolerance import preview
    from los.services.trid_completion import record_tolerance_evidence, record_tolerance_revision
    from tests.services.test_disclosures import at

    key(app_rt, "fee", "revision-fee", credit_request_id=CR)
    put(app_rt, "fee", "revision-fee", "fee_type", "credit_report")
    put(app_rt, "fee", "revision-fee", "amount", Decimal("100.00"))
    app_rt.store.set("fee", "revision-fee", "tolerance_bucket", "zero", source="system_derived", collected_by=USER)
    disclosures.send_loan_estimate(app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 2, 10))
    put(app_rt, "fee", "revision-fee", "amount", Decimal("200.00"))
    revised = disclosures.send_loan_estimate(app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 2, 16))[0]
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


def test_tolerance_two_changes_cross_threshold_on_sufficient_information(app_rt):
    from los.services.tolerance import preview
    from los.services.trid_completion import record_tolerance_evidence, record_tolerance_revision
    from tests.services.test_disclosures import at

    key(app_rt, "fee", "group-fee", credit_request_id=CR)
    put(app_rt, "fee", "group-fee", "fee_type", "credit_report")
    put(app_rt, "fee", "group-fee", "amount", Decimal("1000.00"))
    app_rt.store.set(
        "fee", "group-fee", "tolerance_bucket", "ten_percent_aggregate", source="system_derived", collected_by=USER
    )
    disclosures.send_loan_estimate(app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 1, 15))
    put(app_rt, "fee", "group-fee", "amount", Decimal("1110.00"))
    notice = disclosures.send_loan_estimate(app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 2, 4))[0]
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


def test_tolerance_new_final_charge_has_zero_estimate(app_rt):
    from los.services.tolerance import preview
    from los.services.trid_completion import record_tolerance_evidence

    key(app_rt, "fee", "group", credit_request_id=CR)
    put(app_rt, "fee", "group", "fee_type", "credit_report")
    put(app_rt, "fee", "group", "amount", Decimal("1000.00"))
    app_rt.store.set(
        "fee", "group", "tolerance_bucket", "ten_percent_aggregate", source="system_derived", collected_by=USER
    )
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


def test_tolerance_earlier_legacy_disclosure_blocks_new_baseline(app_rt, monkeypatch):
    from los.services.tolerance import preview
    from los.services.trid_completion import record_tolerance_evidence
    from tests.services.test_disclosures import at

    original = disclosures.content.n08_le_data

    def legacy(*args):
        data = original(*args)
        del data["credit_request_id"]
        return data

    with monkeypatch.context() as patch:
        patch.setattr(disclosures.content, "n08_le_data", legacy)
        disclosures.send_loan_estimate(app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 2, 10))
    disclosures.send_loan_estimate(app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 2, 16))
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


def test_tolerance_initial_cd_can_establish_changed_baseline(app_rt):
    from los.services.tolerance import preview
    from los.services.trid_completion import record_tolerance_evidence, record_tolerance_revision
    from tests.services.test_disclosures import at

    key(app_rt, "fee", "cd-fee", credit_request_id=CR)
    put(app_rt, "fee", "cd-fee", "fee_type", "credit_report")
    put(app_rt, "fee", "cd-fee", "amount", Decimal("100"))
    app_rt.store.set("fee", "cd-fee", "tolerance_bucket", "zero", source="system_derived", collected_by=USER)
    disclosures.send_loan_estimate(app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 2, 10))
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


def test_tolerance_expiration_uses_actual_scoped_intent_and_offer_period(app_rt):
    from los.services.tolerance import preview
    from los.services.trid_completion import record_tolerance_evidence, record_tolerance_revision
    from los.workflow.events import record_event
    from tests.services.test_disclosures import at

    key(app_rt, "fee", "expiry-fee", credit_request_id=CR)
    put(app_rt, "fee", "expiry-fee", "fee_type", "credit_report")
    put(app_rt, "fee", "expiry-fee", "amount", Decimal("100"))
    app_rt.store.set("fee", "expiry-fee", "tolerance_bucket", "zero", source="system_derived", collected_by=USER)
    original = disclosures.send_loan_estimate(app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 2, 1))[0]
    intent = record_event(
        app_rt,
        APP,
        "EV-06",
        by=USER,
        occurred_at=at(2027, 2, 18),
        payload={"credit_request_id": CR, "method": "written", "who": "P1"},
    )
    put(app_rt, "fee", "expiry-fee", "amount", Decimal("200"))
    revised = disclosures.send_loan_estimate(app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 2, 19))[0]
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


def test_tolerance_rate_lock_needs_unlocked_estimate_and_documented_lock(app_rt):
    from los.services.tolerance import preview
    from los.services.trid_completion import record_tolerance_evidence, record_tolerance_revision
    from tests.services.test_disclosures import at

    key(app_rt, "fee", "points", credit_request_id=CR)
    put(app_rt, "fee", "points", "fee_type", "origination")
    put(app_rt, "fee", "points", "amount", Decimal("100"))
    app_rt.store.set("fee", "points", "tolerance_bucket", "zero", source="system_derived", collected_by=USER)
    original = disclosures.send_loan_estimate(app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 2, 10))[0]
    put(app_rt, "fee", "points", "amount", Decimal("200"))
    revised = disclosures.send_loan_estimate(app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 2, 19))[0]
    for document in ("lock-change", "lock-proof", "lock-final"):
        key(app_rt, "document", document)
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


def test_tolerance_credits_without_original_disclosure_fields_need_review(app_rt):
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


def test_tolerance_current_le_has_no_construction_reservation(app_rt):
    import pytest

    from los.errors import FactError
    from los.services.trid_completion import record_tolerance_revision
    from tests.services.test_disclosures import at

    original = disclosures.send_loan_estimate(app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 2, 10))[0]
    key(app_rt, "document", "construction-proof")
    with pytest.raises(FactError, match="not supported"):
        record_tolerance_revision(
            app_rt,
            APP,
            {
                "credit_request_id": CR,
                "communication_id": original,
                "evidence_document_id": "construction-proof",
                "reason": "construction_delay",
                "circumstance_kind": "construction",
                "change_description": "Delay",
                "information_received_at": at(2027, 2, 10),
                "affected_charges": {"fee": "100"},
            },
            by=USER,
        )

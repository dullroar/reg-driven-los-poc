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


def test_tolerance_full_prior_refund_preserves_corrected_disclosure_review(app_rt):
    from los.services.tolerance import preview
    from los.services.trid_completion import record_tolerance_evidence
    from tests.services.test_disclosures import at

    key(app_rt, "fee", "refunded-fee", credit_request_id=CR)
    put(app_rt, "fee", "refunded-fee", "fee_type", "credit_report")
    put(app_rt, "fee", "refunded-fee", "amount", Decimal("100"))
    app_rt.store.set("fee", "refunded-fee", "tolerance_bucket", "zero", source="system_derived", collected_by=USER)
    disclosures.send_loan_estimate(app_rt, APP, by=USER, method=METHOD, sent_at=at(2027, 2, 10))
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

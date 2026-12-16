"""The shorter flood-notice review is scoped evidence, not a legal conclusion."""

import shutil
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from los.clock import FixedClock
from los.db.loader import load_seed
from los.deadlines.engine import deadlines_of
from los.deadlines.flood_sibling_evidence import flood_notice_timing_blocked
from los.rules.engine import run_rules
from los.runtime import close_runtime, open_runtime
from los.services.disclosures import record_flood_notice_receipt, send_flood_notice
from tests.api.test_rdd_escrow_evidence import clock, document, fact
from tests.test_rdd_retention_committee import at

APP = "s06-app-1"
PATH = f"/applications/{APP}/flood-notice-timing-reviews"


def setup_notice(api, *, sender="u-officer", recipient_recorder="u-officer"):
    rt = open_runtime(api.db, clock=FixedClock(at(2027, 3, 1)))
    try:
        with TemporaryDirectory() as directory:
            shutil.copytree(Path.cwd() / "data/seed/s06-flood-home", Path(directory) / "s06-flood-home")
            load_seed(rt.conn, rt.catalog, rt.store, directory)
        run_rules(rt, APP, by="u-officer")
        rt.clock.set(at(2027, 3, 3))
        send_flood_notice(rt, APP, by=sender, method="us_mail", credit_request_id="s06-cr-1")
        record_flood_notice_receipt(rt, APP, rt.clock.now(), by=recipient_recorder)
        row = next(r for r in deadlines_of(rt, APP) if r.deadline_rule_id == "DL-27" and r.cls == "M")
        assert flood_notice_timing_blocked(rt, APP, date(2027, 3, 12))
        return row.deadline_id, row.satisfied_by_event_id
    finally:
        close_runtime(rt)


def blocked(api, closing):
    rt = open_runtime(api.db, clock=FixedClock(at(2027, 3, 3)))
    try:
        return flood_notice_timing_blocked(rt, APP, closing)
    finally:
        close_runtime(rt)


def body(deadline_id, receipt_id, doc):
    return {
        "deadline_id": deadline_id,
        "receipt_event_id": receipt_id,
        "closing_date": "2027-03-12",
        "document_id": doc,
        "reason": "Reviewed the borrower's documented timing circumstances",
        "affirmative": True,
    }


@pytest.mark.operation("flood.record_notice_timing_review")
def test_independent_review_is_authorized_and_current_evidence_bound(api, monkeypatch):
    clock(api, "2027-03-03T10:00:00-06:00")
    deadline, receipt = setup_notice(api)
    doc = document(api, app=APP)
    value = body(deadline, receipt, doc)
    assert api.post(PATH, value, "u-officer").status_code == 403
    assert api.post(PATH, {**value, "affirmative": False}, "u-comp").status_code == 422
    assert api.post(PATH, {**value, "receipt_event_id": receipt + 1000}, "u-comp").status_code == 422
    assert api.post(PATH, {**value, "document_id": "missing"}, "u-comp").status_code == 422
    assert api.post(PATH, {**value, "closing_date": "2027-03-03"}, "u-comp").status_code == 422
    result = api.post(PATH, value, "u-comp")
    assert result.status_code == 200, result.text
    assert api.post(PATH, value, "u-comp").json()["event_id"] == result.json()["event_id"]
    assert not blocked(api, date(2027, 3, 12))
    assert blocked(api, date(2027, 3, 11))
    from los.services import flood_timing_review

    with monkeypatch.context() as scoped:
        scoped.setattr(flood_timing_review, "read_los_setting", lambda *args, **kwargs: None)
        assert blocked(api, date(2027, 3, 12))
    changed = fact(api, "document", doc, {"hash": "b" * 64}, change_reason="Correct the source digest")
    assert changed.status_code == 200, changed.text
    assert blocked(api, date(2027, 3, 12))


@pytest.mark.parametrize("actor", ["sender", "receipt"])
def test_reviewer_must_differ_from_sender_and_receipt_recorder(api, actor):
    clock(api, "2027-03-03T10:00:00-06:00")
    deadline, receipt = setup_notice(
        api,
        sender="u-comp" if actor == "sender" else "u-officer",
        recipient_recorder="u-comp" if actor == "receipt" else "u-officer",
    )
    doc = document(api, app=APP)
    response = api.post(PATH, body(deadline, receipt, doc), "u-comp")
    assert response.status_code == 422
    assert "different reviewer" in response.text
    assert blocked(api, date(2027, 3, 12))


@pytest.mark.operation("flood.record_notice_policy_review")
def test_notice_policy_review_records_scoped_servicing_and_rechecks_document(api, monkeypatch):
    from los.services.flood_notice_review import blocked as policy_blocked

    clock(api, "2027-03-03T10:00:00-06:00")
    deadline, _ = setup_notice(api)
    doc = document(api, app=APP)
    path = f"/applications/{APP}/flood-notice-policy-reviews"
    value = {
        "deadline_id": deadline,
        "document_id": doc,
        "servicing": "self",
        "content_approved": True,
        "comparison_complete": True,
        "servicer": "Fictional lender servicing unit",
        "content_review": "Compared the applicable model with this transaction",
        "comparison_review": "Compared other similar notices",
    }
    rt = open_runtime(api.db, clock=FixedClock(at(2027, 3, 3)))
    try:
        assert policy_blocked(rt, APP, date(2027, 3, 13))
    finally:
        close_runtime(rt)
    assert api.post(path, value, "u-officer").status_code == 403
    assert api.post(path, {**value, "servicing": "outside"}, "u-comp").status_code == 422
    assert api.post(path, {**value, "comparison_review": ""}, "u-comp").status_code == 422
    response = api.post(path, value, "u-comp")
    assert response.status_code == 200, response.text
    rt = open_runtime(api.db, clock=FixedClock(at(2027, 3, 3, 11)))
    try:
        assert not policy_blocked(rt, APP, date(2027, 3, 13))
        from los.services import flood_notice_review

        with monkeypatch.context() as scoped:
            scoped.setattr(flood_notice_review, "read_los_policy_adoption", lambda *args, **kwargs: None)
            assert policy_blocked(rt, APP, date(2027, 3, 13))
    finally:
        close_runtime(rt)
    changed = fact(api, "document", doc, {"hash": "b" * 64}, change_reason="Correct the source digest")
    assert changed.status_code == 200
    rt = open_runtime(api.db, clock=FixedClock(at(2027, 3, 3, 11)))
    try:
        assert policy_blocked(rt, APP, date(2027, 3, 13))
    finally:
        close_runtime(rt)


def test_outside_servicer_requires_transmission_and_prompt_review(api):
    clock(api, "2027-03-03T10:00:00-06:00")
    deadline, _ = setup_notice(api)
    clock(api, "2027-03-03T12:00:00-06:00")
    doc = document(api, app=APP)
    path = f"/applications/{APP}/flood-notice-policy-reviews"
    value = {
        "deadline_id": deadline,
        "document_id": doc,
        "servicing": "outside",
        "content_approved": True,
        "comparison_complete": True,
        "servicer": "Fictional outside servicer",
        "identified_at": "2027-03-03T10:30:00-06:00",
        "transmitted_at": "2027-03-03T10:45:00-06:00",
        "content_review": "Reviewed the model and transaction",
        "comparison_review": "Compared similar notices",
    }
    assert api.post(path, value, "u-comp").status_code == 422
    response = api.post(
        path,
        {**value, "prompt_review": "Reviewed the identification and transmission evidence", "prompt_confirmed": True},
        "u-comp",
    )
    assert response.status_code == 200, response.text


@pytest.mark.operation("flood.record_policy_dispute_review")
def test_disputed_policy_review_is_documented_scoped_and_current(api):
    from decimal import Decimal

    from los.services.flood_policy_review import valid
    from tests.workflow.test_gates_g05_g07 import _fact, _row

    clock(api, "2027-03-03T10:00:00-06:00")
    setup_notice(api)
    rt = open_runtime(api.db, clock=FixedClock(at(2027, 3, 3)))
    try:
        collateral = rt.conn.execute(
            "SELECT collateral_id FROM collateral_link WHERE credit_request_id=? LIMIT 1", ("s06-cr-1",)
        ).fetchone()[0]
        _row(rt, "insurance_policy", "REVIEW-POLICY", collateral_id=collateral)
        _fact(rt, "insurance_policy", "REVIEW-POLICY", "policy_kind", "private")
        _fact(rt, "insurance_policy", "REVIEW-POLICY", "private_policy_basis", "mutual_aid")
        _fact(rt, "insurance_policy", "REVIEW-POLICY", "building_coverage", Decimal("50000"))
        assert not valid(rt, APP, "s06-cr-1", "REVIEW-POLICY")
    finally:
        close_runtime(rt)
    doc = document(api, app=APP)
    path = f"/applications/{APP}/flood-policy-dispute-reviews"
    value = {
        "credit_request_id": "s06-cr-1",
        "policy_id": "REVIEW-POLICY",
        "document_id": doc,
        "qualification": "Specialist experience in private flood policies",
        "dispute": "Reviewed the coverage dispute",
        "decision": "accepted",
    }
    assert api.post(path, value, "u-officer").status_code == 403
    assert api.post(path, {**value, "qualification": ""}, "u-comp").status_code == 422
    result = api.post(path, value, "u-comp")
    assert result.status_code == 200, result.text
    rt = open_runtime(api.db, clock=FixedClock(at(2027, 3, 3, 11)))
    try:
        assert valid(rt, APP, "s06-cr-1", "REVIEW-POLICY")
    finally:
        close_runtime(rt)
    denied = api.post(path, {**value, "decision": "not_accepted"}, "u-comp")
    assert denied.status_code == 200, denied.text
    rt = open_runtime(api.db, clock=FixedClock(at(2027, 3, 3, 11)))
    try:
        assert not valid(rt, APP, "s06-cr-1", "REVIEW-POLICY")
    finally:
        close_runtime(rt)
    assert api.post(path, value, "u-comp").status_code == 200
    changed = fact(
        api, "insurance_policy", "REVIEW-POLICY", {"building_coverage": "51000.00"}, change_reason="Correct the limit"
    )
    assert changed.status_code == 200, changed.text
    rt = open_runtime(api.db, clock=FixedClock(at(2027, 3, 3, 11)))
    try:
        assert not valid(rt, APP, "s06-cr-1", "REVIEW-POLICY")
    finally:
        close_runtime(rt)


def test_seller_assurance_keeps_its_route_with_separate_content_review(api):
    from los.services.flood_notice_review import blocked as policy_blocked

    clock(api, "2027-03-03T10:00:00-06:00")
    rt = open_runtime(api.db, clock=FixedClock(at(2027, 3, 1)))
    try:
        with TemporaryDirectory() as directory:
            shutil.copytree(Path.cwd() / "data/seed/s06-flood-home", Path(directory) / "s06-flood-home")
            load_seed(rt.conn, rt.catalog, rt.store, directory)
        run_rules(rt, APP, by="u-officer")
        row = next(r for r in deadlines_of(rt, APP) if r.deadline_rule_id == "DL-27" and r.cls == "M")
    finally:
        close_runtime(rt)
    seller_doc = api.post(
        "/documents", {"document_type": "flood_seller_assurance", "source": "Fictional assurance"}, "u-officer"
    )
    assert seller_doc.status_code == 200, seller_doc.text
    assurance = {
        "deadline_id": row.deadline_id,
        "recipient_party_id": "s06-party-1",
        "transaction_kind": "sale",
        "seller_name": "Fictional seller",
        "notice_given_on": "2027-03-03",
        "assurance_received_on": "2027-03-03",
        "transaction_on": "2027-03-13",
        "document_id": seller_doc.json()["document_id"],
        "satisfactory": True,
    }
    result = api.post(f"/applications/{APP}/flood-seller-assurances", assurance, "u-officer")
    assert result.status_code == 200, result.text
    doc = document(api, app=APP)
    review = {
        "deadline_id": row.deadline_id,
        "document_id": doc,
        "servicing": "self",
        "content_approved": True,
        "comparison_complete": True,
        "servicer": "Lender servicing",
        "content_review": "Compared the applicable model and transaction",
        "comparison_review": "Compared similar notices",
    }
    result = api.post(f"/applications/{APP}/flood-notice-policy-reviews", review, "u-comp")
    assert result.status_code == 200, result.text
    rt = open_runtime(api.db, clock=FixedClock(at(2027, 3, 3, 11)))
    try:
        assert not policy_blocked(rt, APP, date(2027, 3, 13))
    finally:
        close_runtime(rt)


def test_latest_notice_policy_review_cannot_fall_back_to_older_document(api):
    from los.services.flood_notice_review import blocked as policy_blocked

    clock(api, "2027-03-03T10:00:00-06:00")
    deadline, _ = setup_notice(api)
    older = document(api, app=APP)
    latest = document(api, app=APP, digest="b" * 64)
    path = f"/applications/{APP}/flood-notice-policy-reviews"
    value = {
        "deadline_id": deadline,
        "document_id": older,
        "servicing": "self",
        "content_approved": True,
        "comparison_complete": True,
        "servicer": "Fictional lender servicing unit",
        "content_review": "Reviewed the model and transaction",
        "comparison_review": "Compared similar notices",
    }
    first = api.post(path, value, "u-comp")
    second = api.post(path, {**value, "document_id": latest}, "u-comp")
    assert first.status_code == second.status_code == 200
    assert first.json()["event_id"] != second.json()["event_id"]
    rt = open_runtime(api.db, clock=FixedClock(at(2027, 3, 3, 11)))
    try:
        assert not policy_blocked(rt, APP, date(2027, 3, 13))
    finally:
        close_runtime(rt)
    corrected = fact(api, "document", latest, {"hash": "c" * 64}, change_reason="Correct the source digest")
    assert corrected.status_code == 200, corrected.text
    rt = open_runtime(api.db, clock=FixedClock(at(2027, 3, 3, 11)))
    try:
        from los.services.facts import _escrow_document
        from los.workflow.events import events_of

        first_event = next(
            e
            for e in events_of(rt, APP, "flood_notice_policy_review_recorded")
            if e.event_id == first.json()["event_id"]
        )
        assert _escrow_document(rt, APP, older, first_event.recorded_at) == first_event.payload["document"]
        assert policy_blocked(rt, APP, date(2027, 3, 13))
    finally:
        close_runtime(rt)

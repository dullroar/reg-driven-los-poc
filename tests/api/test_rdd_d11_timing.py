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

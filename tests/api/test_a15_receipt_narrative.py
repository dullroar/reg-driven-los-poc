"""A15 scratch: evidence receipt scope and human-authored narrative provenance."""

import json

import pytest

from tests.api.test_credit_reports import OFFICER, applicant, pull


@pytest.mark.operation("credit_reports.pull", "events.list")
def test_report_received_records_only_the_originating_application_and_no_sensitive_data(api):
    application, party = applicant(api, "000-00-0720")
    other = api.post("/applications", {"channel": "in_person"}, OFFICER).json()["application_id"]
    linked = api.post(
        f"/applications/{other}/parties",
        {"party_id": party, "role": "applicant", "liability": "primary", "signs_note": True},
        OFFICER,
    )
    assert linked.status_code == 200, linked.text
    report = pull(api, party, application)
    assert report.status_code == 200, report.text
    events = api.get(f"/applications/{application}/events", OFFICER).json()["items"]
    received = [item for item in events if item["event_type"] == "credit_report_received"]
    assert len(received) == 1
    event = received[0]
    assert event["recorded_by"] == OFFICER
    assert event["payload"]["party_id"] == party
    assert event["payload"]["credit_report_id"] == report.json()["credit_report_id"]
    assert event["payload"]["source"] == "third_party"
    assert "000-00-0720" not in json.dumps(event)
    assert "score" not in event["payload"] and "tax_id" not in event["payload"]
    listed = api.get(f"/parties/{party}/credit-reports", OFFICER).json()["items"]
    report_row = next(row for row in listed if row["credit_report_id"] == report.json()["credit_report_id"])
    assert event["occurred_at"] == report_row["pulled_at"]
    other_events = api.get(f"/applications/{other}/events", OFFICER).json()["items"]
    assert not [item for item in other_events if item["event_type"] == "credit_report_received"]
    refused = pull(api, "inst-party-appraiser", application)
    assert refused.status_code != 200
    after = api.get(f"/applications/{application}/events", OFFICER).json()["items"]
    assert [e["event_id"] for e in after if e["event_type"] == "credit_report_received"] == [event["event_id"]]


@pytest.mark.operation("underwriting.record_narrative", "facts.record", "facts.history")
def test_narrative_history_identifies_authenticated_writer_without_generic_bypass(api):
    app = "s01-app-1"
    url = f"/applications/{app}/underwriting/narrative"
    writer = "u-uw1"
    result = api.post(url, {"credit_narrative": "Initial analysis."}, writer)
    assert result.status_code == 200, result.text
    result = api.post(url, {"credit_narrative": "The documented cash flow supports the loan."}, writer)
    assert result.status_code == 200, result.text
    history = api.get(f"/entities/application/{app}/facts/credit_narrative/history", writer)
    assert history.status_code == 200, history.text
    versions = history.json()["items"]
    assert len(versions) == 2 and all(item["collected_by"] == writer for item in versions)
    latest = versions[-1]
    assert latest["source"] == "staff_observed" and latest["collected_by"] == writer
    for source in ("staff_observed", "system_derived"):
        refused = api.post(
            f"/entities/application/{app}/facts",
            {"values": {"credit_narrative": "Forged"}, "source": source, "change_reason": "attempt"},
            "u-officer",
        )
        assert refused.status_code == 422, refused.text
    after = api.get(f"/entities/application/{app}/facts/credit_narrative/history", writer).json()["items"]
    assert after == history.json()["items"]


@pytest.mark.operation("underwriting.record_narrative", "facts.record", "facts.history")
def test_narrative_generic_write_rejects_forged_system_or_staff_source(api):
    app = "s01-app-1"
    url = f"/entities/application/{app}/facts"
    for source in ("staff_observed", "system_derived"):
        refused = api.post(url, {"values": {"credit_narrative": "Forged"}, "source": source}, "u-officer")
        assert refused.status_code == 422, refused.text
    history = api.get(f"{url}/credit_narrative/history", "u-uw1")
    assert history.status_code == 200 and history.json()["items"] == []


@pytest.mark.operation("underwriting.record_narrative", "decisions.record", "facts.history")
@pytest.mark.spec("042")
@pytest.mark.parametrize("explicit", [False, True])
def test_narrative_decision_preserves_draft_author_or_records_explicit_decider(api, db_path, explicit):
    from tests.api.test_decisions import APP, APPR1, UW1, set_status

    set_status(db_path, "underwriting")
    written = api.post(
        f"/applications/{APP}/underwriting/narrative", {"credit_narrative": "Analyst's original narrative."}, UW1
    )
    assert written.status_code == 200, written.text
    body = {"decision": "deny", "risk_rating": 7, "reasons": ["credit_history"]}
    if explicit:
        body["credit_narrative"] = "Decider's replacement narrative."
    decided = api.post(f"/applications/{APP}/decision", body, APPR1)
    assert decided.status_code == 200, decided.text
    decision_id = decided.json()["decision_id"]
    prefix = f"/entities/credit_decision/{decision_id}/facts"
    narrative = api.get(f"{prefix}/credit_narrative/history", UW1)
    assert narrative.status_code == 200, narrative.text
    fact = narrative.json()["items"][-1]
    assert fact["value"] == ("Decider's replacement narrative." if explicit else "Analyst's original narrative.")
    assert fact["collected_by"] == (APPR1 if explicit else UW1)
    actor = api.get(f"{prefix}/decided_by/history", UW1)
    assert actor.status_code == 200, actor.text
    assert actor.json()["items"][-1]["value"] == [APPR1]
    assert actor.json()["items"][-1]["collected_by"] == APPR1


@pytest.mark.operation("catalog.entity")
def test_narrative_catalog_is_human_evidence_but_generic_screen_keeps_it_read_only(api):
    from los.web.forms import fields_for

    description = api.get("/catalog/entities/application", "u-officer")
    assert description.status_code == 200
    (item,) = [f for f in fields_for(description.json(), {}) if f.attribute == "credit_narrative"]
    assert item.obligation_class == "E" and not item.editable


@pytest.mark.operation("decisions.record", "facts.history")
def test_narrative_legacy_draft_preserves_recorded_source_and_author(api, db_path):
    from los.clock import FixedClock
    from los.runtime import close_runtime, open_runtime
    from tests.api.conftest import NOW, REFERENCE_DIR
    from tests.api.test_decisions import APP, APPR1, UW1, set_status

    set_status(db_path, "underwriting")
    rt = open_runtime(api.db, clock=FixedClock(NOW), reference_dir=REFERENCE_DIR)
    try:
        rt.store.set(
            "application", APP, "credit_narrative", "Legacy analyst draft.", source="system_derived", collected_by=UW1
        )
    finally:
        close_runtime(rt)
    result = api.post(
        f"/applications/{APP}/decision", {"decision": "deny", "risk_rating": 7, "reasons": ["credit_history"]}, APPR1
    )
    assert result.status_code == 200, result.text
    decision_id = result.json()["decision_id"]
    history = api.get(f"/entities/credit_decision/{decision_id}/facts/credit_narrative/history", UW1)
    assert history.status_code == 200, history.text
    (fact,) = history.json()["items"]
    assert (fact["source"], fact["collected_by"]) == ("staff_observed", UW1)
    original = api.get(f"/entities/application/{APP}/facts/credit_narrative/history", UW1)
    assert original.status_code == 200, original.text
    (draft,) = original.json()["items"]
    assert (draft["source"], draft["collected_by"], draft["value"]) == ("system_derived", UW1, "Legacy analyst draft.")


@pytest.mark.operation("decisions.record")
def test_narrative_author_cannot_be_supplied_in_decision_body(api):
    body = {
        "decision": "deny",
        "risk_rating": 7,
        "reasons": ["credit_history"],
        "credit_narrative": "Decision text.",
        "narrative_author": "someone-else",
    }
    response = api.post("/applications/s01-app-1/decision", body, "u-appr1")
    assert response.status_code == 400

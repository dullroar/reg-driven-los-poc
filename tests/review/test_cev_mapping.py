"""A collateral review commits the relied-on original for the selected request."""

import json
from datetime import UTC, datetime
from types import SimpleNamespace as Row

from los.review import cev


def _records(monkeypatch):
    book = datetime(2027, 3, 9, 12, tzinfo=UTC)
    approval = datetime(2027, 3, 3, 12, tzinfo=UTC)
    appraised = datetime(2027, 3, 2, 12, tzinfo=UTC)
    decisions = [
        Row(
            event_id=10,
            occurred_at=approval,
            recorded_at=approval,
            payload={"decision": "approve", "approved_request_ids": ["loan"]},
        )
    ]
    evaluations = [Row(event_id=8, occurred_at=appraised, recorded_at=appraised, payload={"valuation_id": "value"})]
    versions = [
        {
            "event_id": 8,
            "materiality": "original",
            "request_ids": '["loan"]',
            "valuation_id": "value",
            "collateral_id": "property",
            "recorded_at": appraised.isoformat(),
            "facts_json": json.dumps({"valuation_kind": "appraisal", "effective_date": "2027-03-01"}),
        }
    ]
    terms = [{"term_set_id": 1, "amount": "285000.00", "recorded_at": approval.isoformat()}]
    relied = Row(value=True, collected_at=approval.isoformat())
    rt = Row(
        conn=Row(execute=lambda sql, _: Row(fetchall=lambda: versions if "valuation_version" in sql else terms)),
        store=Row(get=lambda *args: relied),
    )
    trid = (
        {"case": {"secured_by_real_property_or_cooperative_unit": True}},
        [{"field": "/secured_by_real_property_or_cooperative_unit", "source_ref": "ref-real-property"}],
    )
    monkeypatch.setattr(cev, "events_of", lambda rt, app, event: decisions if event == "EV-10" else evaluations)
    return (
        lambda: cev.valuation_case(rt, "app", "loan", "ref-request", book, b"secret", trid),
        versions,
        decisions,
        relied,
    )


def test_decision_and_original_record_keep_distinct_sources(monkeypatch):
    read, _, _, _ = _records(monkeypatch)
    case, evidence = read()
    assert case["case"]["transaction_date"] == "2027-03-03"
    assert case["case"]["collateral"][0]["evaluation"] == {"kind": "appraisal", "value_date_stated": True}
    assert "lender_is_system_institution" not in case["case"]
    refs = {item["field"]: item["source_ref"] for item in evidence}
    assert refs["/property_taken_as_security_or_leased"] == "ref-real-property"
    assert refs["/collateral/0/evaluation/kind"] != refs["/transaction_date"]


def test_revised_unselected_and_unrelied_versions_hold(monkeypatch):
    read, versions, decisions, relied = _records(monkeypatch)
    versions[0]["materiality"] = "material"
    assert read() is None
    versions[0]["materiality"] = "original"
    decisions[0].payload["approved_request_ids"] = ["another-request"]
    assert read() is None
    decisions[0].payload["approved_request_ids"] = ["loan"]
    relied.value = False
    assert read() is None

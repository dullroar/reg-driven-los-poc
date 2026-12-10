import json
from datetime import UTC, datetime

import pytest

from los.errors import FactError
from los.services.hvcre_reclassification import reclassify
from tests.workflow.test_gates_g01_g04 import APP, REQUEST, _determine, _fact, _row, grt  # noqa: F401


def evidence_document(rt, doc):
    _row(rt, "document", doc)
    _fact(rt, "document", doc, "document_type", "other", "staff_observed")
    _fact(rt, "document", doc, "source", f"Fictional source of {doc}", "staff_observed")
    _fact(rt, "document", doc, "received_or_generated_at", rt.clock.now(), "staff_observed")


def ready(rt):
    _row(rt, "collateral", "C1")
    _row(rt, "collateral_link", "CL1", credit_request_id=REQUEST, collateral_id="C1")
    _row(rt, "loan", "L1", credit_request_id=REQUEST)
    for doc in ("D1", "D2", "D3"):
        evidence_document(rt, doc)
    _fact(rt, "loan", "L1", "booked_at", datetime(2027, 2, 1, tzinfo=UTC))
    rt.conn.execute(
        "INSERT INTO origination_snapshot (loan_id, written_at, written_by, content) VALUES (?, ?, ?, ?)",
        (
            "L1",
            "2027-02-01T00:00:00+00:00",
            "setup",
            json.dumps(
                {
                    "credit_request_id": REQUEST,
                    "term_sets": {"booked": {"amount": "2000000"}},
                    "collateral": [{"collateral_id": "C1", "link_id": "CL1"}],
                }
            ),
        ),
    )
    _determine(rt, "AR-19", REQUEST, "hvcre")
    rt.conn.execute(
        "UPDATE determination SET subject_entity='credit_request' WHERE rule_id='AR-19' AND subject_id=?", (REQUEST,)
    )


def evidence():
    return {
        "collateral_id": "C1",
        "completion_evidence": {
            "document_id": "D1",
            "substantially_complete": True,
            "credit_request_id": REQUEST,
            "collateral_id": "C1",
            "observed_at": "2027-02-28T12:00:00+00:00",
        },
        "cash_flow_evidence": {
            "document_id": "D2",
            "supports_debt_service": True,
            "supports_expenses": True,
            "basis": "observed_property_cash_flow",
            "period_start": "2027-02-01",
            "period_end": "2027-02-28",
            "criterion_reference": "UW1",
            "criterion_version": "1",
            "credit_request_id": REQUEST,
            "collateral_id": "C1",
            "observed_at": "2027-02-28T12:00:00+00:00",
        },
        "current_exposure": {
            "loan_id": "L1",
            "credit_request_id": REQUEST,
            "as_of": "2027-03-01",
            "outstanding_principal": "1900000",
            "undisbursed": "100000",
            "document_id": "D3",
        },
        "underwriting_criterion": {"reference": "UW1", "version": "1"},
        "weight_basis": {
            "exposure_class": "ordinary_corporate",
            "other_subpart_d_treatment": False,
            "source": "capital assessment",
            "as_of": "2027-03-01",
        },
    }


def test_reclass_requires_both_evidence_and_keeps_history(grt):  # noqa: F811
    ready(grt)
    data = evidence()
    data.pop("cash_flow_evidence")
    with pytest.raises(FactError):
        reclassify(grt, REQUEST, by="u-approver", **data)
    assert not grt.conn.execute("SELECT 1 FROM event WHERE event_type='EV-20'").fetchone()


@pytest.mark.spec("AT-43", "EV-20")
def test_reclass_records_supported_weight_with_original_intact(grt):  # noqa: F811
    ready(grt)
    original = grt.conn.execute("SELECT content FROM origination_snapshot WHERE loan_id='L1'").fetchone()[0]
    source = grt.store.get("document", "D2", "source").fact_id
    result = reclassify(grt, REQUEST, by="u-approver", **evidence())
    events = grt.conn.execute("SELECT * FROM event WHERE event_type='EV-20'").fetchall()
    assert len(events) == 1
    rows = grt.conn.execute(
        "SELECT outcome FROM determination WHERE rule_id='AR-19' AND subject_id=? ORDER BY determination_id", (REQUEST,)
    ).fetchall()
    assert rows[0]["outcome"] == "hvcre"
    assert rows[-1]["outcome"] == "not_hvcre"
    assert result["risk_weight_pct"] == "100"
    assert grt.conn.execute("SELECT content FROM origination_snapshot WHERE loan_id='L1'").fetchone()[0] == original
    recorded = grt.store.get("hvcre_reclassification", result["reclassification_id"], "cash_flow_evidence")
    assert recorded.value["document_fact_ids"]["source"] == source
    grt.store.set(
        "document",
        "D2",
        "source",
        "Amended metadata",
        source="staff_observed",
        collected_by="setup",
        change_reason="Correct the document label",
    )
    assert grt.store.get("document", "D2", "source").fact_id != source
    readback = grt.store.get("hvcre_reclassification", result["reclassification_id"], "cash_flow_evidence")
    assert readback.value == recorded.value


@pytest.mark.parametrize(
    "update",
    [
        {"current_exposure": None},
        {
            "current_exposure": {
                "loan_id": "OTHER",
                "credit_request_id": REQUEST,
                "as_of": "2027-03-01",
                "outstanding_principal": "1",
                "undisbursed": "0",
                "document_id": "D3",
            }
        },
        {
            "current_exposure": {
                "loan_id": "L1",
                "credit_request_id": REQUEST,
                "as_of": "2099-01-01",
                "outstanding_principal": "1",
                "undisbursed": "0",
                "document_id": "D3",
            }
        },
        {
            "cash_flow_evidence": {
                "document_id": "D2",
                "credit_request_id": REQUEST,
                "collateral_id": "C1",
                "observed_at": "2027-02-28T12:00:00+00:00",
                "supports_debt_service": True,
                "supports_expenses": False,
                "basis": "observed_property_cash_flow",
                "period_start": "2027-02-01",
                "period_end": "2027-02-28",
                "criterion_reference": "UW1",
                "criterion_version": "1",
            }
        },
    ],
)
def test_reclass_requires_current_scope_and_positive_conditions(grt, update):  # noqa: F811
    ready(grt)
    with pytest.raises(FactError):
        reclassify(grt, REQUEST, by="u-approver", **{**evidence(), **update})
    assert not grt.conn.execute("SELECT 1 FROM event WHERE event_type='EV-20'").fetchone()


def test_reclass_omitted_weight_stays_unresolved(grt):  # noqa: F811
    ready(grt)
    data = evidence()
    data.pop("weight_basis")
    assert reclassify(grt, REQUEST, by="u-approver", **data)["risk_weight_pct"] is None


def test_reclass_missing_document_does_not_write(grt):  # noqa: F811
    ready(grt)
    data = evidence()
    data["completion_evidence"]["document_id"] = "DOES-NOT-EXIST"
    with pytest.raises(FactError):
        reclassify(grt, REQUEST, by="u-approver", **data)
    assert not grt.conn.execute("SELECT 1 FROM hvcre_reclassification").fetchone()


@pytest.mark.parametrize(
    "change",
    [
        {"basis": "future_projected"},
        {"period_end": "2027-03-02"},
        {"period_start": "2027-03-01"},
        {"period_end": None},
    ],
)
def test_reclass_requires_cash_flow_generated_during_observed_period(grt, change):  # noqa: F811
    ready(grt)
    data = evidence()
    data["cash_flow_evidence"].update(change)
    with pytest.raises(FactError, match="observed property income period"):
        reclassify(grt, REQUEST, by="u-approver", **data)
    assert not grt.conn.execute("SELECT 1 FROM hvcre_reclassification").fetchone()


def test_reclass_rejects_live_collateral_link_not_in_booking(grt):  # noqa: F811
    ready(grt)
    _row(grt, "collateral", "C2")
    _row(grt, "collateral_link", "CL2", credit_request_id=REQUEST, collateral_id="C2")
    data = evidence()
    data["collateral_id"] = "C2"
    for kind in ("completion_evidence", "cash_flow_evidence"):
        data[kind]["collateral_id"] = "C2"
    with pytest.raises(FactError, match="financed collateral on the booked request"):
        reclassify(grt, REQUEST, by="u-approver", **data)
    assert not grt.conn.execute("SELECT 1 FROM hvcre_reclassification").fetchone()


def test_reclass_zero_principal_positive_undisbursed_and_zero_total(grt):  # noqa: F811
    ready(grt)
    data = evidence()
    data["current_exposure"]["outstanding_principal"] = "0"
    data["current_exposure"]["undisbursed"] = "100"
    assert reclassify(grt, REQUEST, by="u-approver", **data)["risk_weight_pct"] == "100"


def test_reclass_zero_total_is_refused(grt):  # noqa: F811
    ready(grt)
    data = evidence()
    data["current_exposure"]["outstanding_principal"] = "0"
    data["current_exposure"]["undisbursed"] = "0"
    with pytest.raises(FactError):
        reclassify(grt, REQUEST, by="u-approver", **data)


def test_reclass_generic_fact_write_cannot_forge_record(grt):  # noqa: F811
    from los.services.facts import record_facts

    ready(grt)
    _row(grt, "hvcre_reclassification", "H-FAKE", credit_request_id=REQUEST)
    with pytest.raises(FactError):
        record_facts(
            grt,
            "hvcre_reclassification",
            "H-FAKE",
            {"completion_finding": "Y"},
            by="u-approver",
            source="staff_observed",
        )


def test_reclass_history_exposes_authorized_current_and_original(grt):  # noqa: F811
    from los.services.hvcre_reclassification import reclassifications

    ready(grt)
    before = reclassifications(grt, REQUEST)
    assert before["items"] == []
    reclassify(grt, REQUEST, by="u-approver", **evidence())
    read = reclassifications(grt, REQUEST)
    assert len(read["items"]) == 1
    assert read["items"][0]["prior_outcome"] == "hvcre"
    assert read["items"][0]["current_outcome"] == "not_hvcre"
    assert read["items"][0]["current_risk_weight_pct"] == "100"

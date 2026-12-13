from datetime import UTC, datetime
from decimal import Decimal

from los.rules.base import evaluate
from tests.rules.test_ar19 import context


def reclassification_context(*, changes=None, event=True, weight=True):
    ctx = context()
    source = ctx._source
    source._children[("credit_request", "CR1", "hvcre_reclassification")] = ["H1"]
    source._parents[("hvcre_reclassification", "H1", "credit_request")] = "CR1"
    source._facts[("hvcre_reclassification", "H1")] = {
        "collateral_id": "C1",
        "completion_finding": "Y",
        "completion_evidence": {
            "document_id": "D1",
            "substantially_complete": True,
            "credit_request_id": "CR1",
            "collateral_id": "C1",
            "observed_at": "2027-03-01T11:00:00+00:00",
        },
        "cash_flow_finding": "Y",
        "cash_flow_evidence": {
            "document_id": "D2",
            "supports_debt_service": True,
            "supports_expenses": True,
            "basis": "observed_property_cash_flow",
            "period_start": "2027-02-01",
            "period_end": "2027-02-28",
            "criterion_reference": "UW1",
            "criterion_version": "1",
            "credit_request_id": "CR1",
            "collateral_id": "C1",
            "observed_at": "2027-03-01T11:00:00+00:00",
        },
        "underwriting_criterion": {"reference": "UW1", "version": "1"},
        "approved_by": "u-officer",
        "decided_at": datetime(2027, 3, 1, 12, tzinfo=UTC),
        "prior_determination_id": "123",
        **(changes or {}),
    }
    if weight:
        source._facts[("hvcre_reclassification", "H1")]["post_reclassification_weight_basis"] = {
            "exposure_class": "ordinary_corporate",
            "other_subpart_d_treatment": False,
            "source": "capital analysis",
            "as_of": "2027-03-01",
        }
    source.reclassification_event = lambda request_id, record_id: (
        {
            "event_id": 20,
            "prior_determination_id": "123",
            "occurred_at": "2027-03-01T12:00:00+00:00",
            "recorded_at": "2027-03-01T12:00:00+00:00",
            "recorded_by": "u-officer",
        }
        if event
        else None
    )
    return ctx


def test_reclass_supported_corporate_weight_after_authorized_event():
    result = evaluate("AR-19", reclassification_context(), "CR1")
    assert result.outcome == "not_hvcre"
    assert result.details["exclusion"] == "reclassified"
    assert Decimal(result.details["risk_weight_pct"]) == Decimal("100")


def test_reclass_weight_remains_unknown_when_basis_missing():
    result = evaluate("AR-19", reclassification_context(weight=False), "CR1")
    assert result.outcome == "not_hvcre"
    assert result.details["exclusion"] == "reclassified"
    assert result.details["risk_weight_pct"] is None


def test_reclass_no_event_or_both_scoped_findings_cannot_reclassify():
    for ctx in (
        reclassification_context(event=False),
        reclassification_context(changes={"cash_flow_finding": "N"}),
        reclassification_context(
            changes={"completion_evidence": {"document_id": "D1", "credit_request_id": "OTHER", "collateral_id": "C1"}}
        ),
    ):
        result = evaluate("AR-19", ctx, "CR1")
        assert result.outcome != "not_hvcre" or result.details["exclusion"] != "reclassified"


def test_reclass_sqlite_event_identity_and_timing():
    import json
    import sqlite3

    from los.rules.sources import DatabaseSource

    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("CREATE TABLE credit_request (id TEXT, application_id TEXT)")
    conn.execute(
        "CREATE TABLE determination (determination_id INTEGER, rule_id TEXT, subject_id TEXT, "
        "subject_entity TEXT, outcome TEXT, evaluated_at TEXT)"
    )
    conn.execute(
        "CREATE TABLE event (event_id INTEGER, application_id TEXT, event_type TEXT, occurred_at TEXT, "
        "recorded_at TEXT, recorded_by TEXT, payload TEXT)"
    )
    conn.execute("INSERT INTO credit_request VALUES ('CR1','APP1')")
    conn.execute(
        "INSERT INTO determination VALUES (123,'AR-19','CR1','credit_request','hvcre','2027-03-01T10:00:00+00:00')"
    )
    payload = json.dumps({"credit_request_id": "CR1", "reclassification_id": "H1", "prior_determination_id": "123"})
    conn.execute(
        "INSERT INTO event VALUES (1,'APP1','EV-20','2027-03-01T12:00:00+00:00',"
        "'2027-03-01T12:00:00+00:00','u-officer',?)",
        (payload,),
    )
    source = object.__new__(DatabaseSource)
    source.conn = conn
    assert source.reclassification_event("CR1", "H1")["prior_determination_id"] == "123"
    assert source.reclassification_event("OTHER", "H1") is None
    assert source.reclassification_event("CR1", "OTHER") is None
    conn.execute("UPDATE event SET event_type='wrong'")
    assert source.reclassification_event("CR1", "H1") is None
    conn.execute("UPDATE event SET event_type='EV-20'")
    conn.execute("UPDATE determination SET outcome='not_hvcre'")
    assert source.reclassification_event("CR1", "H1") is None
    conn.execute("UPDATE determination SET outcome='hvcre', evaluated_at='2027-03-02T10:00:00+00:00'")
    assert source.reclassification_event("CR1", "H1") is None


def test_reclass_contradictory_event_actor_or_time_cannot_authorize():
    ctx = reclassification_context()
    ctx._source.reclassification_event = lambda *_: {
        "event_id": "1",
        "prior_determination_id": "123",
        "occurred_at": "2027-03-02T12:00:00+00:00",
        "recorded_at": "2027-03-02T12:00:00+00:00",
        "recorded_by": "wrong",
    }
    assert evaluate("AR-19", ctx, "CR1").outcome == "indeterminate"


def test_reclass_future_evidence_cannot_support_earlier_decision():
    future = {
        "document_id": "D2",
        "credit_request_id": "CR1",
        "collateral_id": "C1",
        "observed_at": "2027-03-02T11:00:00+00:00",
    }
    ctx = reclassification_context(changes={"cash_flow_evidence": future})
    assert evaluate("AR-19", ctx, "CR1").outcome == "indeterminate"


def test_reclass_conflicting_post_weight_source_stays_unknown():
    ctx = reclassification_context()
    ctx._source._facts[("hvcre_reclassification", "H1")]["post_reclassification_weight_basis"][
        "other_subpart_d_treatment"
    ] = True
    result = evaluate("AR-19", ctx, "CR1")
    assert result.details["exclusion"] == "reclassified"
    assert result.details["risk_weight_pct"] is None


def test_reclass_event_with_forecast_only_cash_flow_stays_indeterminate():
    ctx = reclassification_context()
    ctx._source._facts[("hvcre_reclassification", "H1")]["cash_flow_evidence"]["basis"] = "future_projected"
    result = evaluate("AR-19", ctx, "CR1")
    assert result.outcome == "indeterminate"
    assert result.details.get("risk_weight_pct") is None


def test_reclass_with_a_known_failed_condition_names_the_failure_and_keeps_hold():
    for field in ("completion_finding", "cash_flow_finding"):
        result = evaluate("AR-19", reclassification_context(changes={field: "N"}), "CR1")
        assert result.outcome == "indeterminate"
        assert "failed" in result.rationale.lower()
        assert field in result.rationale
        assert result.missing_facts == ()


def test_reclass_missing_condition_stays_unknown_without_claiming_failure():
    ctx = reclassification_context()
    del ctx._source._facts[("hvcre_reclassification", "H1")]["completion_finding"]
    result = evaluate("AR-19", ctx, "CR1")
    assert result.outcome == "indeterminate"
    assert "failed" not in result.rationale.lower()


def test_reclass_with_evidenced_incomplete_property_keeps_prior_hvcre_and_hold():
    ctx = reclassification_context(changes={"completion_finding": "N"})
    ctx._source._facts[("hvcre_reclassification", "H1")]["completion_evidence"]["substantially_complete"] = False
    result = evaluate("AR-19", ctx, "CR1")
    assert result.outcome == "indeterminate"
    assert result.details["prior_outcome"] == "hvcre"
    assert "completion_finding" in result.details["invalid_reclassification_conditions"]

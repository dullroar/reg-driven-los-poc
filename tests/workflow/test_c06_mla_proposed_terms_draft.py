from los.workflow.decision import normalize_proposed_terms


def test_mla_proposed_terms_exact_field_comparison_and_missing_review():
    valid = {
        "r1": {
            "amount": "25000.00",
            "rate": "6.000",
            "maturity_date": "2028-02-01",
            "first_payment_date": "2027-03-01",
            "accrual_basis": "actual_365",
            "payment_frequency": "monthly",
            "payment_amount": "2200.00",
        }
    }
    normalized = normalize_proposed_terms(valid)
    assert normalized["r1"]["amount"] == "25000.00"
    changed = {"r1": {**valid["r1"], "payment_amount": "2200.01"}}
    assert normalize_proposed_terms(changed) != normalized
    assert normalize_proposed_terms({"r1": {"amount": "25000"}}) is None


def test_mla_actual_decision_gate_receives_exact_normalized_terms(monkeypatch):
    from types import SimpleNamespace

    from los.workflow import decision, gates

    seen = []
    monkeypatch.setitem(gates.GATES, "G-03", lambda rt, app, **kw: seen.append(kw) or SimpleNamespace(passed=True))
    terms = {
        "r1": {
            "amount": "25000.00",
            "rate": "6.000",
            "maturity_date": "2028-02-01",
            "first_payment_date": "2027-03-01",
            "accrual_basis": "actual_365",
            "payment_frequency": "monthly",
            "payment_amount": "2200.00",
        }
    }
    assert decision._gate_blockers(None, "app", "approve", terms) == []
    assert seen == [{"decision": "approve", "proposed_terms": terms}]


def test_mla_mapr_evidence_needs_exact_request_and_terms():
    from los.workflow.gates.mla_mapr_draft import matching_terms

    terms = {
        "amount": "25000.00",
        "rate": "6.000",
        "maturity_date": "2028-02-01",
        "first_payment_date": "2027-03-01",
        "accrual_basis": "actual_365",
        "payment_frequency": "monthly",
        "payment_amount": "2200.00",
    }
    evidence = {"credit_request_id": "r1", "terms": terms}
    assert matching_terms(evidence, "r1", {"r1": terms})
    assert not matching_terms(evidence, "r2", {"r2": terms})
    assert not matching_terms(evidence, "r1", {"r1": {**terms, "payment_amount": "2200.01"}})
    assert not matching_terms(evidence, "r1", None)


def test_mla_operation_recheck_receives_same_proposed_terms(monkeypatch):
    from types import SimpleNamespace

    import pytest

    from los.errors import ControlError
    from los.operations import decisions
    from los.operations.registry import GateBlocked
    from los.workflow import decision

    sent = {
        "r1": {
            "amount": "25000.00",
            "rate": "6.000",
            "maturity_date": "2028-02-01",
            "first_payment_date": "2027-03-01",
            "accrual_basis": "actual_365",
            "payment_frequency": "monthly",
            "payment_amount": "2200.00",
        }
    }
    monkeypatch.setattr(decisions, "require_application", lambda *a: None)

    def denied(*args, **kwargs):
        raise ControlError("blocked", spec_ids=("G-03",))

    monkeypatch.setattr(decisions.decision_service, "decide", denied)
    monkeypatch.setattr(decision, "proposed_decision_terms", lambda *a: sent)
    seen = []
    monkeypatch.setattr(decisions, "check", lambda *a, **kw: seen.append(kw) or SimpleNamespace(passed=False))
    call = SimpleNamespace(
        path={"application_id": "app"},
        body={"decision": "approve", "risk_rating": 3, "approved_terms": sent},
        user={"user_id": "officer"},
        rt=None,
    )
    with pytest.raises(GateBlocked):
        decisions.record_decision(call)
    assert seen == [{"decision": "approve", "proposed_terms": sent}]

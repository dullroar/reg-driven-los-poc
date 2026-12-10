"""The HPML rate test and the second-appraisal question have separate statuses."""

import pytest


@pytest.mark.spec("AR-05")
@pytest.mark.operation("determinations.run", "determinations.get", "regimes.status")
def test_hpml_pending_second_appraisal_has_named_attention_and_independent_duties(api):
    app, request, user = "s01-app-1", "s01-cr-1", "u-officer"
    priced = api.post(
        f"/credit-requests/{request}/pricing",
        {"terms": {"note_rate": "8.050", "rate_type": "fixed", "rate_set_date": "2027-03-01"}},
        user,
    )
    assert priced.status_code == 200, priced.text
    assert priced.json()["rate_spread"] == "1.500"
    run = api.post(f"/applications/{app}/determinations/run", {}, user)
    assert run.status_code == 200, run.text
    items = api.get(f"/applications/{app}/determinations", user).json()["items"]
    summary = next(item for item in items if item["rule_id"] == "AR-05" and item["subject_id"] == request)
    assert any("seller_acquisition_date" in name for name in summary["missing_facts"]), summary["missing_facts"]
    assert summary["outcome"] == "hpml", summary
    detail = api.get(f"/determinations/{summary['determination_id']}", user).json()
    assert detail["details"]["second_appraisal_status"] == "pending"
    assert detail["details"]["second_appraisal_required"] is None
    assert detail["details"]["appraisal_required"] is True
    assert isinstance(detail["details"]["escrow_required"], bool)
    assert any("seller" in name or "contract" in name for name in detail["missing_facts"])
    regimes = api.get(f"/applications/{app}/regimes", "u-comp").json()["regimes"]
    hpml = next(item for item in regimes if item["regime_id"] == "hpml")
    assert hpml["mark"] == "attention"
    assert any(reason["rule"] == "AR-05" and "second appraisal" in reason["text"].lower() for reason in hpml["reasons"])
    asked = api.post(
        f"/determinations/{summary['determination_id']}/override",
        {"outcome": "not_hpml", "reason": "A reviewer requested a different outcome."},
        user,
    )
    assert asked.status_code == 200, asked.text
    approved = api.post(f"/overrides/{asked.json()['override_id']}/approve", {}, "u-appr1")
    assert approved.status_code == 200, approved.text
    marks = api.get(f"/applications/{app}/regimes", "u-comp").json()["regimes"]
    hpml = next(item for item in marks if item["regime_id"] == "hpml")
    assert hpml["mark"] == "attention"
    assert any(reason["rule"] == "AR-05" and "second appraisal" in reason["text"].lower() for reason in hpml["reasons"])

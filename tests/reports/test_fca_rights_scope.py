"""Part 617 decision coverage is independent of the EIR result."""

from types import SimpleNamespace

import pytest

from los.reports import regimes
from los.rules.fca_rights_scope import decision_scope
from tests.reports.test_regimes import APP, CR, _deadline, _determine, _row, marks
from tests.reports.test_regimes import home as home_fixture

fca_home = pytest.fixture(name="home")(home_fixture.__wrapped__)


def authority(rt, value, request=CR):
    rt.store.set("credit_request", request, "fca_lending_authority", value, source="seed", collected_by="setup")


@pytest.mark.spec("094", "DL-18")
def test_consumer_producer_with_no_eir_has_covered_decision_and_missed_notice(home):
    _determine(home, "AR-01", CR, "consumer")
    _determine(home, "AR-10", APP, "farmer_rancher_aquatic")
    authority(home, "producer")
    assert decision_scope(home, APP, CR).state == "covered"
    assert marks(home)["fca_borrower_rights"].mark == regimes.IN_COMPLIANCE
    _deadline(home, "DL-18", "missed", "2027-02-01")
    result = marks(home)["fca_borrower_rights"]
    assert result.mark == regimes.OUT_OF_COMPLIANCE
    assert any(reason.rule == "DL-18" for reason in result.reasons)


@pytest.mark.spec("094")
@pytest.mark.parametrize("kind", ["rural_home_613_3030", "farm_service_613_3020"])
def test_exclusion_only_decides_subpart_d(home, kind):
    authority(home, kind)
    assert decision_scope(home, APP, CR).state == "excluded"
    _determine(home, "AR-09", CR, "required")
    _deadline(home, "DL-24", "missed", "2027-02-01")
    assert marks(home)["fca_borrower_rights"].mark == regimes.OUT_OF_COMPLIANCE


@pytest.mark.spec("094", "DT-1")
def test_unknown_authority_needs_attention_not_grey(home):
    assert decision_scope(home, APP, CR).state == "unknown"
    assert marks(home)["fca_borrower_rights"].mark == regimes.ATTENTION
    authority(home, "producer")
    assert decision_scope(home, APP, CR).state == "unknown"  # rural-home class alone is not producer proof
    assert decision_scope(home, APP, "other-request").state == "unknown"


@pytest.mark.spec("094", "DT-1")
def test_mixed_request_cannot_borrow_its_siblings_authority(home):
    _determine(home, "AR-10", APP, "farmer_rancher_aquatic")
    authority(home, "producer")
    _row(home, "credit_request", "CR2", application_id=APP)
    _determine(home, "AR-09", "CR2", "not_required")
    assert decision_scope(home, APP, CR).state == "covered"
    assert decision_scope(home, APP, "CR2").state == "unknown"
    assert marks(home)["fca_borrower_rights"].mark == regimes.ATTENTION


@pytest.mark.spec("DL-19", "DL-23")
@pytest.mark.parametrize("rule_id", ["DL-19", "DL-23"])
@pytest.mark.parametrize(("status", "due"), [("missed", "2027-02-01"), ("open", "2027-03-02")])
def test_an_applicant_action_window_is_not_a_lender_breach(home, rule_id, status, due):
    _determine(home, "AR-10", APP, "farmer_rancher_aquatic")
    authority(home, "producer")
    _deadline(home, rule_id, status, due)
    assert marks(home)["fca_borrower_rights"].mark == regimes.IN_COMPLIANCE
    row = home.conn.execute("SELECT status FROM deadline WHERE deadline_rule_id = ?", (rule_id,)).fetchone()
    assert row["status"] == status


@pytest.mark.spec("094", "DL-19")
def test_adverse_notice_without_actual_receipt_needs_attention(home, monkeypatch):
    from los.deadlines import fca_notice_evidence

    _determine(home, "AR-10", APP, "farmer_rancher_aquatic")
    authority(home, "producer")
    _row(home, "credit_decision", "D1", application_id=APP)
    home.store.set("credit_decision", "D1", "decision", "deny", source="seed", collected_by="setup")
    original = regimes.events_of
    monkeypatch.setattr(
        regimes,
        "events_of",
        lambda rt, app, kind=None: (
            [SimpleNamespace(payload={"decision_id": "D1"})] if kind == "EV-10" else original(rt, app, kind)
        ),
    )
    monkeypatch.setattr(fca_notice_evidence, "required_notice_recipients", lambda *args: ["P1"])
    monkeypatch.setattr(fca_notice_evidence, "written_notice_sends", lambda *args: {"P1": object()})
    monkeypatch.setattr(fca_notice_evidence, "latest_actual_receipt", lambda *args, **kwargs: None)
    result = marks(home)["fca_borrower_rights"]
    assert result.mark == regimes.ATTENTION
    assert any(reason.rule == "DL-19" and "P1" in reason.text for reason in result.reasons)
    monkeypatch.setattr(fca_notice_evidence, "latest_actual_receipt", lambda *args, **kwargs: object())
    assert marks(home)["fca_borrower_rights"].mark == regimes.IN_COMPLIANCE

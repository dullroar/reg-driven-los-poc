"""Prove local domain projection and electronic withdrawal without disclosing recipients."""

from datetime import timedelta

from los.notices.send import record_electronic_evidence
from los.reports.compliance_file import compliance_file

APP = "s01-app-1"


def _domains(rt):
    found = compliance_file(rt, APP, include_suite_directory=True)["suite_directory"]
    assert found["status"] == "available"
    return {row["key"]: row for row in found["domains"]}


def test_agreement_then_withdrawal_has_its_own_status(seeded_rt):
    rt = seeded_rt
    at = rt.clock.now()
    record_electronic_evidence(
        rt,
        APP,
        "s01-party-1",
        "agreement",
        at - timedelta(days=2),
        {"reference": "synthetic agreement"},
        by="u-officer",
    )
    before = _domains(rt)
    assert before["esign"]["state"] == "missing_evidence"
    record_electronic_evidence(
        rt,
        APP,
        "s01-party-1",
        "withdrawal",
        at - timedelta(days=1),
        {"reference": "synthetic withdrawal"},
        by="u-officer",
    )
    start = rt.conn.total_changes
    after = _domains(rt)
    assert rt.conn.total_changes == start
    assert after["esign"]["state"] == "review_required"
    assert "withdrawn" in after["esign"]["reason"]
    assert {k: v for k, v in before.items() if k != "esign"} == {k: v for k, v in after.items() if k != "esign"}
    assert "s01-party-1" not in repr(after)


def test_split_domains_use_separate_local_evidence(seeded_rt, monkeypatch):
    from los.reports import regimes

    received = {}
    actual = regimes._Application.status

    def record_rules(app, regime):
        received.setdefault(regime.regime_id, []).append((regime.rules, regime.deadlines))
        return actual(app, regime)

    monkeypatch.setattr(regimes._Application, "status", record_rules)
    found = _domains(seeded_rt)
    assert received["reg_z_trid"][-2][0] == ("AR-22",)
    assert received["reg_z_trid"][-2][1] == ()
    assert received["reg_z_trid"][-1][0] == ("AR-03", "AR-04")
    assert received["ecoa"][-1][0] == ("AR-06", "G-03")
    assert found["vmi"]["state"] in {"missing_evidence", "not_applicable", "local_evidence"}

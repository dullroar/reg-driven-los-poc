"""The MLA card reports coverage and unproved origination duties separately."""

import pytest

from los.reports import regimes
from los.rules.base import RULES, RuleInfo
from tests.reports.test_regimes import APP, CR, _determine, _row


@pytest.fixture
def mla_file(rt, monkeypatch):
    monkeypatch.setitem(
        RULES,
        "AR-21",
        RuleInfo("AR-21", "credit_request", (), "test", lambda *_: None, ("covered", "not_covered", "indeterminate")),
    )
    _row(rt, "application", APP)
    _row(rt, "credit_request", CR, application_id=APP)
    return rt


def current(rt):
    return next(item for item in regimes.regime_statuses(rt, APP) if item.regime_id == "mla")


@pytest.mark.parametrize(
    ("outcome", "expected"),
    [
        ("covered", "attention"),
        ("not_covered", "not_applicable"),
        ("indeterminate", "attention"),
    ],
)
def test_mla_regime_fictional_determination_never_claims_unproved_duties(mla_file, outcome, expected):
    _determine(mla_file, "AR-21", CR, outcome)
    mark = current(mla_file)
    assert mark.mark == expected
    assert any(reason.rule == "AR-21" and reason.subject_id == CR for reason in mark.reasons)
    if outcome == "covered":
        assert any("evidence" in reason.text.lower() for reason in mark.reasons)


def test_mla_regime_is_fifteenth_and_missing_result_needs_attention(mla_file):
    rows = regimes.load_regimes(mla_file.reference_dir)
    assert len(rows) == 15 and rows[-1].regime_id == "mla" and rows[-1].sort_order == 15
    assert current(mla_file).mark == "attention"


def test_mla_regime_override_cannot_hide_actual_covered_result(mla_file):
    determination = _determine(mla_file, "AR-21", CR, "covered")
    mla_file.conn.execute(
        "INSERT INTO determination_override (determination_id, outcome, reason, requested_by, "
        "approved_by, authority, approved_at)"
        " VALUES (?, 'not_covered', 'synthetic', 'u1', 'u2', 'test', '2027-01-01')",
        (determination,),
    )
    assert current(mla_file).mark == "attention"


def test_mla_regime_does_not_show_raw_source_details(mla_file):
    determination = _determine(mla_file, "AR-21", CR, "covered")
    mla_file.conn.execute(
        "UPDATE determination SET details=? WHERE determination_id=?",
        ('{"source":"simulation","covered_borrower_lookup_detail":"private synthetic indicator"}', determination),
    )
    rendered = " ".join(reason.text for reason in current(mla_file).reasons)
    assert "private synthetic indicator" not in rendered

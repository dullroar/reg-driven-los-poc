"""B06 test-first: decision grade and nominal map, not an exposure assessment."""

import pytest

from los.errors import ControlError, FactError
from los.workflow.decision import decisions_without_delegation
from los.workflow.events import events_of
from tests.workflow.test_decision import APP, REQUEST, _approve, drt  # noqa: F401


@pytest.mark.spec("042", "AT-46")
def test_rating_grade_11_persisted_with_same_delegation_12_refused(drt):  # noqa: F811
    drt.conn.execute("UPDATE delegation SET weakest_risk_rating=11 WHERE delegation_id='DEL-AP1'")
    with pytest.raises(ControlError):
        _approve(drt, rating=12)
    assert drt.conn.execute("SELECT count(*) FROM credit_decision").fetchone()[0] == 0
    decision = _approve(drt, rating=11)
    assert drt.store.get("credit_decision", decision, "risk_rating").value == "11"
    assert events_of(drt, APP, "EV-10")[-1].payload["risk_rating"] == 11
    assert decisions_without_delegation(drt) == []


@pytest.mark.parametrize("invalid", [15, 0, 1.0, True, "11"])
def test_rating_invalid_integer_not_accepted(drt, invalid):  # noqa: F811
    with pytest.raises(FactError):
        _approve(drt, rating=invalid)
    assert not drt.conn.execute("SELECT 1 FROM credit_decision").fetchall()


def test_rating_catalog_membership_is_authoritative(drt, monkeypatch):  # noqa: F811
    drt.conn.execute("UPDATE delegation SET weakest_risk_rating=11 WHERE delegation_id='DEL-AP1'")
    original = drt.catalog.codes
    monkeypatch.setattr(drt.catalog, "codes", lambda code_set: [c for c in original(code_set) if c.code != "11"])
    with pytest.raises(FactError):
        _approve(drt, rating=11)
    assert not drt.conn.execute("SELECT 1 FROM credit_decision").fetchall()


def test_rating_14_catalog_value_persists_with_actual_delegation(drt):  # noqa: F811
    drt.conn.execute("UPDATE delegation SET weakest_risk_rating=14 WHERE delegation_id='DEL-AP1'")
    decision = _approve(drt, rating=14)
    assert drt.store.get("credit_decision", decision, "risk_rating").value == "14"


def test_rating_out_of_catalog_delegation_ceiling_does_not_grant_authority(drt, monkeypatch):  # noqa: F811
    drt.conn.execute("UPDATE delegation SET weakest_risk_rating=13 WHERE delegation_id='DEL-AP1'")
    original = drt.catalog.codes
    monkeypatch.setattr(drt.catalog, "codes", lambda code_set: [c for c in original(code_set) if c.code != "13"])
    with pytest.raises(ControlError):
        _approve(drt, rating=11)
    assert not drt.conn.execute("SELECT 1 FROM credit_decision").fetchall()


@pytest.mark.parametrize(
    "grade,label",
    [
        (9, "Acceptable"),
        (10, "Special Mention"),
        (11, "Substandard, viable"),
        (12, "Substandard, nonviable"),
        (13, "Doubtful"),
        (14, "Loss"),
    ],
)
def test_rating_nominal_map_is_not_actual_ucs_or_lgd(grade, label):
    from los.risk_rating import nominal_class

    assert nominal_class(grade) == label
    assert nominal_class(15) is None

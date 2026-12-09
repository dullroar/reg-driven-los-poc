"""G-08 separates recorded actions from determination readiness."""

from datetime import date, datetime
from zoneinfo import ZoneInfo

from los.reports import hmda
from los.workflow.events import record_event
from los.workflow.gates import check
from tests.reports.test_reports import APP, COMPLIANCE, CR, QUARTER, _fact, hrt  # noqa: F401


def test_g08_lock_conflict_and_missing_date_are_not_missing_ar08(hrt):  # noqa: F811
    _fact(hrt, "application", APP, "status", "inquiry", source="system_derived")
    result = check(hrt, "G-08", "", quarter=QUARTER)
    assert [b.code for b in result.blockers] == ["G08_ACTION_STATE_CONFLICT"]
    assert APP in result.blockers[0].text and CR in result.blockers[0].text


def test_g08_lock_preserves_dated_denial_during_review(hrt):  # noqa: F811
    _fact(hrt, "application", APP, "action_taken", "denied", source="system_derived")
    _fact(hrt, "application", APP, "status", "under_review", source="system_derived")
    assert hmda.classify_final_actions(hrt, QUARTER)[0].assessment == "unverified"
    zone = ZoneInfo("America/Chicago")
    record_event(
        hrt,
        APP,
        "state_changed",
        by="u-compliance",
        occurred_at=datetime(2027, 2, 15, 10, tzinfo=zone),
        payload={"from": "underwriting", "to": "denied"},
    )
    record_event(
        hrt,
        APP,
        "state_changed",
        by="u-compliance",
        occurred_at=datetime(2027, 2, 16, 10, tzinfo=zone),
        payload={"from": "denied", "to": "under_review"},
    )
    assert hmda.classify_final_actions(hrt, QUARTER)[0].assessment == "consistent"
    _fact(hrt, "application", APP, "status", "underwriting", source="system_derived")
    assert hmda.classify_final_actions(hrt, QUARTER)[0].assessment == "unverified"


def test_g08_lock_detects_changed_same_quarter_action_date(hrt):  # noqa: F811
    hmda.build_quarter(hrt, QUARTER, by="u-compliance", user_roles=COMPLIANCE)
    _fact(hrt, "application", APP, "action_taken_date", date(2027, 2, 16), source="system_derived")
    assert "G08_ROW_STALE" in {b.code for b in check(hrt, "G-08", "", quarter=QUARTER).blockers}

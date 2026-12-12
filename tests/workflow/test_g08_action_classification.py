"""G-08 separates recorded actions from determination readiness."""

from datetime import date, datetime
from unittest.mock import patch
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
    assert hmda.classify_final_actions(hrt, QUARTER)[0].assessment == "conflict"
    record_event(
        hrt,
        APP,
        "committee_decision_made",
        by="u-compliance",
        occurred_at=datetime(2027, 2, 17, 10, tzinfo=zone),
        payload={"upheld": False},
    )
    record_event(
        hrt,
        APP,
        "state_changed",
        by="u-compliance",
        occurred_at=datetime(2027, 2, 17, 11, tzinfo=zone),
        payload={"from": "under_review", "to": "underwriting"},
    )
    assert hmda.classify_final_actions(hrt, QUARTER)[0].assessment == "unverified"


def test_g08_lock_preview_marks_conflict_invalid(hrt):  # noqa: F811
    _fact(hrt, "application", APP, "status", "inquiry", source="system_derived")
    preview = hmda.preview_quarter(hrt, QUARTER, by="u-compliance", user_roles=COMPLIANCE)
    assert "conflicts with workflow status" in str(preview[0][1])
    hmda.build_quarter(hrt, QUARTER, by="u-compliance", user_roles=COMPLIANCE)
    row = hrt.conn.execute(
        "SELECT validated, problems FROM hmda_register_row WHERE credit_request_id = ?", (CR,)
    ).fetchone()
    assert row["validated"] == 0 and "conflicts with workflow status" in row["problems"]


def test_g08_lock_detects_changed_same_quarter_action_date(hrt):  # noqa: F811
    hmda.build_quarter(hrt, QUARTER, by="u-compliance", user_roles=COMPLIANCE)
    _fact(hrt, "application", APP, "action_taken_date", date(2027, 2, 16), source="system_derived")
    assert "G08_ROW_STALE" in {b.code for b in check(hrt, "G-08", "", quarter=QUARTER).blockers}


def test_g08_lock_malformed_action_date_is_unverified(hrt):  # noqa: F811
    original = hmda.fact_value
    for invalid in ("2027-02-15", datetime(2027, 2, 15)):

        def read(rt, entity, entity_id, attribute, value=invalid):
            if entity == "application" and entity_id == APP and attribute == "action_taken_date":
                return value
            return original(rt, entity, entity_id, attribute)

        with patch.object(hmda, "fact_value", side_effect=read):
            item = hmda.classify_final_actions(hrt, QUARTER)[0]
            assert item.assessment == "unverified" and item.action_date is None

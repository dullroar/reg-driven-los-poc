"""A condition is open only when its rule says that it applies (finding F-06, DT-1, gate G-05)."""

import json
from datetime import datetime
from pathlib import Path

import pytest

import los.workflow.gates  # noqa: F401  (registers the gates)
from los.db.loader import load_seed
from los.deadlines.conditions import condition_state, condition_status
from los.operations.deadlines import list_deadlines
from los.operations.registry import Call
from los.rules.engine import run_rules
from los.workflow.events import record_event
from los.workflow.gates import condition_blocker

SEED_DIR = Path(__file__).resolve().parents[2] / "data" / "seed"
APP = "APP1"
CR = "CR1"
LINK = "CL1"
NOW = "2027-01-01T00:00:00+00:00"


def determine(rt, rule_id, entity, subject_id, outcome, **details):
    rt.conn.execute(
        "UPDATE determination SET superseded_at = ? WHERE rule_id = ? AND subject_id = ? AND superseded_at IS NULL",
        (NOW, rule_id, subject_id),
    )
    rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, evaluated_at)"
        " VALUES (?, '1', ?, ?, ?, ?, ?)",
        (rule_id, entity, subject_id, outcome, json.dumps(details), NOW),
    )


@pytest.fixture
def app_rt(rt):
    rt.conn.execute("INSERT INTO application (id, created_at, created_by) VALUES (?, ?, 'u1')", (APP, NOW))
    rt.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES (?, ?, ?, 'u1')", (CR, APP, NOW)
    )
    return rt


def add_link(rt):
    rt.conn.execute("INSERT INTO collateral (id, created_at, created_by) VALUES ('COL1', ?, 'u1')", (NOW,))
    rt.conn.execute(
        "INSERT INTO collateral_link (id, credit_request_id, collateral_id, created_at, created_by)"
        " VALUES (?, ?, 'COL1', ?, 'u1')",
        (LINK, CR, NOW),
    )


def conditions(rt, application_id):
    result = list_deadlines(Call(rt=rt, user=None, path={"application_id": application_id}))
    return {row["deadline_rule_id"]: row for row in result["conditions"]}


# -- the finding: the denied agricultural operating loan of the seed ------------------------------


@pytest.fixture
def s07_rt(rt):
    load_seed(rt.conn, rt.catalog, rt.store, SEED_DIR)
    return rt


def test_s07_without_rules_shows_no_rule_condition_as_open(s07_rt):
    found = conditions(s07_rt, "s07-app")
    for rule_id in ("DL-14a", "DL-17", "DL-24", "DL-30", "DL-33"):
        assert found[rule_id]["state"] == "not_determined", rule_id


@pytest.mark.spec("DL-17")
def test_s07_after_the_rules_shows_the_hpml_escrow_as_not_applicable(s07_rt):
    run_rules(s07_rt, "s07-app")
    found = conditions(s07_rt, "s07-app")
    assert found["DL-17"]["state"] == "not_applicable"
    assert "AR-05" in found["DL-17"]["reason"]
    assert found["DL-14a"]["state"] != "open"


@pytest.mark.spec("DL-17")
def test_s07_seed_denial_ends_duties_only_at_recorded_occurrence(s07_rt):
    s07_rt.clock.set(datetime.fromisoformat("2027-04-01T09:59:59-05:00"))
    assert conditions(s07_rt, "s07-app")["DL-17"]["state"] == "not_determined"
    s07_rt.clock.set(datetime.fromisoformat("2027-04-01T10:00:00-05:00"))
    result = conditions(s07_rt, "s07-app")["DL-17"]
    assert result["state"] == "not_applicable"
    assert "denied" in result["reason"]


# -- the states -----------------------------------------------------------------------------------

# (condition, AR rule, subject entity, subject, outcome that applies, its details, outcome that does not, its details)
CASES = [
    ("DL-17", "AR-05", "credit_request", CR, "hpml", {"escrow_required": True}, "not_hpml", {"escrow_required": False}),
    ("DL-24", "AR-09", "credit_request", CR, "required", {}, "not_required", {}),
    ("DL-30", "AR-18", "credit_request", CR, "notice_required", {}, "not_applicable", {}),
    ("DL-26", "AR-16", "collateral_link", LINK, "designated_loan", {}, "no_structure", {}),
    ("DL-27", "AR-16", "collateral_link", LINK, "designated_loan", {"notice_required": True}, "not_in_sfha", {}),
    ("DL-28", "AR-16", "collateral_link", LINK, "designated_loan", {}, "not_in_sfha", {}),
    ("DL-29", "AR-16", "collateral_link", LINK, "designated_loan", {"escrow_required": True}, "not_in_sfha", {}),
    ("DL-33", "AR-12", "application", APP, "notice_required", {}, "in_territory", {}),
]


@pytest.mark.spec("DT-1")
@pytest.mark.parametrize("case", CASES, ids=[c[0] for c in CASES])
def test_state_follows_the_determination(app_rt, case):
    rule_id, source, entity, subject, yes, yes_details, no, no_details = case
    add_link(app_rt)
    if rule_id == "DL-30":
        app_rt.conn.execute("INSERT INTO party (id, created_at, created_by) VALUES ('P1', ?, 'u1')", (NOW,))
        app_rt.conn.execute(
            "INSERT INTO application_party (id, application_id, party_id, created_at, created_by)"
            " VALUES ('AP1', ?, 'P1', ?, 'u1')",
            (APP, NOW),
        )
        app_rt.store.set("party", "P1", "party_kind", "individual", source="seed", collected_by="u1")
        app_rt.store.set("application_party", "AP1", "role", "applicant", source="seed", collected_by="u1")

    def check(state):
        status = condition_status(app_rt, APP, rule_id)
        assert status.state == state
        assert rule_id in status.reason and source in status.reason
        # DT-1: the gate reads `not_determined` in the same way as `open`.
        gate_state = condition_state(app_rt, APP, rule_id)
        assert gate_state == ("open" if state == "not_determined" else state)
        assert (condition_blocker(app_rt, APP, rule_id) is None) == (state == "not_applicable")

    check("not_determined")
    determine(app_rt, source, entity, subject, "indeterminate")
    check("not_determined")
    determine(app_rt, source, entity, subject, yes, **yes_details)
    check("open")
    determine(app_rt, source, entity, subject, no, **no_details)
    check("not_applicable")


def test_one_link_that_applies_gives_open_when_another_link_is_not_determined(app_rt):
    add_link(app_rt)
    app_rt.conn.execute(
        "INSERT INTO collateral_link (id, credit_request_id, collateral_id, created_at, created_by)"
        " VALUES ('CL2', ?, 'COL1', ?, 'u1')",
        (CR, NOW),
    )
    determine(app_rt, "AR-16", "collateral_link", "CL2", "designated_loan")
    assert condition_status(app_rt, APP, "DL-28").state == "open"


def test_a_condition_with_no_determination_rule_is_open(app_rt):
    for rule_id in ("DL-25", "DL-34"):
        status = condition_status(app_rt, APP, rule_id)
        assert status.state == "open"
        assert rule_id in status.reason


def test_met_condition(app_rt):
    record_event(app_rt, APP, "escrow_account_established", by="u1")
    status = condition_status(app_rt, APP, "DL-17")
    assert status.state == "met"
    assert "DL-17" in status.reason


def test_waived_condition(app_rt):
    determine(app_rt, "AR-05", "credit_request", CR, "hpml", escrow_required=True)
    record_event(app_rt, APP, "determinations_changed", by="u1")
    app_rt.conn.execute("UPDATE deadline SET status = 'waived' WHERE deadline_rule_id = 'DL-17'")
    status = condition_status(app_rt, APP, "DL-17")
    assert status.state == "waived"
    assert "DL-17" in status.reason


def test_the_operation_gives_the_state_and_one_sentence(app_rt):
    for row in conditions(app_rt, APP).values():
        assert row["state"] in ("not_applicable", "not_determined", "open", "met", "waived")
        assert row["deadline_rule_id"] in row["reason"]
        assert row["reason"].endswith(".") and ". " not in row["reason"]

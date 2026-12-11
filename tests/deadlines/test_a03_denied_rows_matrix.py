"""Seven conditions across denial, withdrawal and reversal (a03)."""

import json
from datetime import timedelta

import pytest

import los.deadlines.conditions  # noqa: F401 - register condition functions
import los.deadlines.notice_clocks  # noqa: F401 - register notice functions
import los.deadlines.trid  # noqa: F401 - register TRID functions
from los.deadlines.conditions import condition_state, condition_status
from los.deadlines.engine import deadlines_of, mark_missed
from los.reports.regimes import regime_statuses
from los.reports.worklists import work_lists
from los.workflow.events import events_of, record_event

APP = "A03-A"
REQUEST = "A03-R"
LINK = "A03-L"
RULES = ("DL-17", "DL-26", "DL-27", "DL-28", "DL-29", "DL-33", "DL-34")
STOPS = {
    "DL-17": "escrow_account_established",
    "DL-26": "flood_determination_completed",
    "DL-27": "notice_received:N-06",
    "DL-28": "flood_insurance_in_force",
    "DL-29": "notice_sent:N-07",
    "DL-33": "territory_requirement_met",
    "DL-34": "lending_limit_checked",
}


def determine(rt, rule, entity, subject, outcome, details):
    rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, evaluated_at)"
        " VALUES (?, '1', ?, ?, ?, ?, ?)",
        (rule, entity, subject, outcome, json.dumps(details), rt.clock.now().isoformat()),
    )


@pytest.fixture
def case(rt):
    now = rt.clock.now().isoformat()
    rt.conn.execute("INSERT INTO application (id, created_at, created_by) VALUES (?, ?, 'u')", (APP, now))
    rt.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES (?, ?, ?, 'u')",
        (REQUEST, APP, now),
    )
    rt.conn.execute("INSERT INTO collateral (id, created_at, created_by) VALUES ('A03-C', ?, 'u')", (now,))
    rt.conn.execute(
        "INSERT INTO collateral_link (id, credit_request_id, collateral_id, created_at, created_by)"
        " VALUES (?, ?, 'A03-C', ?, 'u')",
        (LINK, REQUEST, now),
    )
    determine(rt, "AR-05", "credit_request", REQUEST, "hpml", {"escrow_required": True})
    determine(
        rt, "AR-16", "collateral_link", LINK, "designated_loan", {"notice_required": True, "escrow_required": True}
    )
    determine(rt, "AR-12", "application", APP, "notice_required", {})
    record_event(rt, APP, "EV-01", by="u")
    record_event(rt, APP, "determinations_changed", by="u", payload={"expected_closing_date": "2027-04-01"})
    return rt


def rows(rt, rule):
    return [row for row in deadlines_of(rt, APP) if row.deadline_rule_id == rule and row.cls == "M"]


def act(rt, event_type, **payload):
    rt.clock.set(rt.clock.now() + timedelta(hours=1))
    return record_event(rt, APP, event_type, by="u", payload=payload)


@pytest.mark.spec("DL-17", "DL-26", "DL-27", "DL-28", "DL-29", "DL-33", "DL-34")
@pytest.mark.parametrize("rule", RULES)
@pytest.mark.parametrize("terminal", ["denied", "withdrawn"])
def test_denied_or_withdrawn_closes_each_future_duty(case, rule, terminal):
    assert rows(case, rule) and condition_state(case, APP, rule) == "open"
    if terminal == "denied":
        act(case, "EV-10", decision="deny")
    else:
        act(case, "EV-12")
    assert condition_state(case, APP, rule) == "not_applicable"
    assert condition_status(case, APP, rule).state == "not_applicable"
    assert rows(case, rule)[-1].status == "not_applicable"


@pytest.mark.spec("DL-17", "DL-26", "DL-27", "DL-28", "DL-29", "DL-33", "DL-34")
@pytest.mark.parametrize("rule", RULES)
def test_reversed_denial_reopens_each_applicable_future_duty(case, rule):
    assert condition_state(case, APP, rule) == "open"
    act(case, "EV-10", decision="deny")
    assert condition_state(case, APP, rule) == "not_applicable"
    act(case, "committee_decision_made", upheld=False)
    assert condition_state(case, APP, rule) == "open"
    assert condition_status(case, APP, rule).state == "open"
    assert rows(case, rule)[-1].status == "open"


@pytest.mark.spec("DL-17", "DL-26", "DL-27", "DL-28", "DL-29", "DL-33", "DL-34")
@pytest.mark.parametrize("rule", RULES)
def test_reversed_denial_requires_fresh_proof_when_old_act_has_no_scope(case, rule, establish_escrow):
    if rule == "DL-29":
        from los.services.disclosures import send_flood_escrow_notice

        now = case.clock.now().isoformat()
        case.conn.execute("INSERT INTO party (id, created_at, created_by) VALUES ('P1', ?, 'u')", (now,))
        case.conn.execute(
            "INSERT INTO application_party (id, application_id, party_id, created_at, created_by)"
            " VALUES ('AP1', ?, 'P1', ?, 'u')",
            (APP, now),
        )
        case.conn.execute(
            "INSERT INTO flood_determination (id, collateral_id, created_at, created_by)"
            " VALUES ('FD1', 'A03-C', ?, 'u')",
            (now,),
        )
        for entity, entity_id, attribute, value in (
            ("collateral", "A03-C", "address", {"line": "1 Example Road"}),
            ("flood_determination", "FD1", "in_sfha", "Y"),
            ("flood_determination", "FD1", "community_participates", "Y"),
            ("flood_determination", "FD1", "flood_zone", "ae"),
        ):
            case.store.set(entity, entity_id, attribute, value, source="seed", collected_by="u")

        def deliver():
            case.clock.set(case.clock.now() + timedelta(hours=1))
            send_flood_escrow_notice(case, APP, by="u", method="us_mail", credit_request_id=REQUEST)
            return events_of(case, APP, "notice_sent:N-06")[-1]
    elif rule == "DL-17":

        def deliver():
            case.clock.set(case.clock.now() + timedelta(hours=1))
            return establish_escrow(case, APP, REQUEST, "u")
    else:

        def deliver():
            return act(case, STOPS[rule])

    previous = deliver()
    assert condition_state(case, APP, rule) == "met"
    act(case, "EV-10", decision="deny")
    act(case, "committee_decision_made", upheld=False)
    assert condition_state(case, APP, rule) == "open"
    assert any(row.status == "met" and row.satisfied_by_event_id == previous.event_id for row in rows(case, rule))
    fresh = deliver()
    assert condition_state(case, APP, rule) == "met"
    assert any(row.status == "met" and row.satisfied_by_event_id == fresh.event_id for row in rows(case, rule))


@pytest.mark.spec("DL-26")
def test_reversed_denial_new_collateral_needs_its_own_fresh_flood_determination(case):
    previous = act(case, "flood_determination_completed")
    act(case, "EV-10", decision="deny")
    act(case, "committee_decision_made", upheld=False)
    now = case.clock.now().isoformat()
    case.conn.execute("INSERT INTO collateral (id, created_at, created_by) VALUES ('A03-C2', ?, 'u')", (now,))
    case.conn.execute(
        "INSERT INTO collateral_link (id, credit_request_id, collateral_id, created_at, created_by)"
        " VALUES ('A03-L2', ?, 'A03-C2', ?, 'u')",
        (REQUEST, now),
    )
    determine(
        case,
        "AR-16",
        "collateral_link",
        "A03-L2",
        "designated_loan",
        {"notice_required": True, "escrow_required": True},
    )
    act(case, "determinations_changed")
    assert condition_state(case, APP, "DL-26") == "open"
    assert any(row.satisfied_by_event_id == previous.event_id for row in rows(case, "DL-26"))
    fresh = act(
        case,
        "flood_determination_completed",
        credit_request_id=REQUEST,
        collateral_link_ids=[LINK, "A03-L2"],
        note="Both collateral determinations completed",
    )
    assert condition_state(case, APP, "DL-26") == "met"
    assert any(row.satisfied_by_event_id == fresh.event_id for row in rows(case, "DL-26"))


@pytest.mark.spec("DL-27")
def test_denied_file_preserves_previously_missed_history(case):
    row = rows(case, "DL-27")[0]
    mark_missed(case, row.due_at + timedelta(days=1))
    assert rows(case, "DL-27")[0].status == "missed"
    case.clock.set(case.clock.now() + timedelta(days=40))
    act(case, "EV-10", decision="deny")
    assert any(item.status == "missed" and item.due_at == row.due_at for item in rows(case, "DL-27"))
    assert condition_state(case, APP, "DL-27") == "not_applicable"
    flood = next(item for item in regime_statuses(case, APP) if item.regime_id == "flood")
    assert not any(reason.rule == "DL-27" and reason.mark == "out_of_compliance" for reason in flood.reasons)


@pytest.mark.spec("DL-27")
def test_denied_file_does_not_report_future_flood_duty_as_missed(case):
    act(case, "EV-10", decision="deny")
    mark_missed(case, rows(case, "DL-27")[0].due_at + timedelta(days=1))
    flood = next(item for item in regime_statuses(case, APP) if item.regime_id == "flood")
    assert not any(reason.rule == "DL-27" and reason.mark == "out_of_compliance" for reason in flood.reasons)


@pytest.mark.spec("DL-27")
def test_denied_file_keeps_missed_breach_for_existing_loan(case):
    case.conn.execute(
        "INSERT INTO loan (id, credit_request_id, created_at, created_by) VALUES ('A03-LOAN', ?, ?, 'u')",
        (REQUEST, case.clock.now().isoformat()),
    )
    row = rows(case, "DL-27")[0]
    mark_missed(case, row.due_at + timedelta(days=1))
    case.clock.set(case.clock.now() + timedelta(days=40))
    act(case, "EV-10", decision="deny")
    assert rows(case, "DL-27")[0].status == "missed"
    flood = next(item for item in regime_statuses(case, APP) if item.regime_id == "flood")
    assert any(reason.rule == "DL-27" and reason.mark == "out_of_compliance" for reason in flood.reasons)


@pytest.mark.spec("DL-27")
def test_denied_flood_notice_leaves_representative_worklist(case):
    case.store.set("application", APP, "assigned_csr_user_id", "u", source="seed", collected_by="u")
    case.store.set("application", APP, "status", "underwriting", source="system_derived", collected_by="u")
    user = {"user_id": "u", "roles": ["customer_service_rep"], "party_id": None}

    def due_ids():
        sections = work_lists(case, user)
        return {
            item["deadline_rule_id"]
            for section in sections
            for row in section["rows"]
            for item in row.get("notices_due", [])
            if row["application_id"] == APP
        }

    assert "DL-27" in due_ids()
    act(case, "EV-10", decision="deny")
    case.store.set(
        "application",
        APP,
        "status",
        "denied",
        source="system_derived",
        collected_by="u",
        change_reason="Decision recorded",
    )
    assert "DL-27" not in due_ids()


@pytest.mark.spec("DL-17", "DL-26", "DL-27", "DL-28", "DL-29", "DL-33", "DL-34")
@pytest.mark.parametrize("terminal", ["denied", "withdrawn"])
@pytest.mark.parametrize("proof", ["loan", "commitment"])
def test_denied_or_withdrawn_file_keeps_existing_extension_duties(case, terminal, proof):
    if proof == "loan":
        case.conn.execute(
            "INSERT INTO loan (id, credit_request_id, created_at, created_by) VALUES ('A03-LOAN', ?, ?, 'u')",
            (REQUEST, case.clock.now().isoformat()),
        )
    else:
        case.store.set("credit_request", REQUEST, "commitment_amount", "5000", source="seed", collected_by="u")
    if terminal == "denied":
        act(case, "EV-10", decision="deny")
    else:
        act(case, "EV-12")
    for rule in RULES:
        assert condition_state(case, APP, rule) == "open", rule
        assert condition_status(case, APP, rule).state == "open", rule

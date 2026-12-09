"""N-06 and N-07 delivery evidence for the same credit request."""

import json
from pathlib import Path

import pytest

from los.db.loader import load_seed
from los.deadlines.conditions import condition_state
from los.errors import ControlError, FactError
from los.notices.content import n07_data
from los.notices.render import render
from los.rules.engine import run_rules
from los.services import disclosures
from los.services.disclosures import send_flood_escrow_notice, send_flood_notice
from los.workflow.events import events_of, record_event

APP = "s06-app-1"
REQUEST = "s06-cr-1"


@pytest.fixture
def flood_escrow(rt):
    load_seed(rt.conn, rt.catalog, rt.store, Path(__file__).resolve().parents[2] / "data" / "seed")
    run_rules(rt, APP, by="u-officer")
    return rt


@pytest.mark.spec("N-06", "N-07", "DL-29")
def test_flood_escrow_notice_is_delivered_with_the_flood_notice(flood_escrow):
    ids = send_flood_notice(flood_escrow, APP, by="u-officer", method="us_mail", credit_request_id=REQUEST)
    (n06,) = events_of(flood_escrow, APP, "notice_sent:N-06")
    (n07,) = events_of(flood_escrow, APP, "notice_sent:N-07")
    assert n06.payload["credit_request_id"] == n07.payload["credit_request_id"] == REQUEST
    assert n06.payload["flood_notice_pair_id"] == n07.payload["flood_notice_pair_id"]
    assert n06.payload["communication_ids"] == ids
    assert n06.payload["paired_communication_ids"] == n07.payload["communication_ids"]
    assert n06.occurred_at == n07.occurred_at
    assert condition_state(flood_escrow, APP, "DL-29") == "met"
    assert condition_state(flood_escrow, APP, "DL-27") != "met"


@pytest.mark.spec("N-06", "N-07", "DL-29")
def test_flood_escrow_naked_or_unrelated_send_does_not_clear_dl29(flood_escrow):
    record_event(flood_escrow, APP, "notice_sent:N-07", by="u-officer", payload={"credit_request_id": "other"})
    assert condition_state(flood_escrow, APP, "DL-29") == "open"


@pytest.mark.spec("N-06", "N-07", "DL-29")
def test_flood_escrow_notice_rejects_oral_and_retry_does_not_duplicate(flood_escrow):
    with pytest.raises(ControlError):
        send_flood_notice(flood_escrow, APP, by="u-officer", method="oral", credit_request_id=REQUEST)
    assert not events_of(flood_escrow, APP, "notice_sent:N-06")
    first = send_flood_escrow_notice(flood_escrow, APP, by="u-officer", method="us_mail", credit_request_id=REQUEST)
    again = send_flood_escrow_notice(flood_escrow, APP, by="u-officer", method="us_mail", credit_request_id=REQUEST)
    assert first == again
    assert len(events_of(flood_escrow, APP, "notice_sent:N-06")) == 1
    assert len(events_of(flood_escrow, APP, "notice_sent:N-07")) == 1
    with pytest.raises(FactError):
        send_flood_escrow_notice(flood_escrow, APP, by="u-officer", method="invalid", credit_request_id=REQUEST)
    courier = send_flood_escrow_notice(flood_escrow, APP, by="u-officer", method="courier", credit_request_id=REQUEST)
    assert courier != first
    assert len(events_of(flood_escrow, APP, "notice_sent:N-06")) == 2


@pytest.mark.spec("N-07", "DL-29")
def test_flood_escrow_conditional_exception_still_requires_notice(flood_escrow):
    row = flood_escrow.conn.execute(
        "SELECT determination_id, details FROM determination WHERE rule_id = 'AR-16'"
        " AND subject_id = 's06-cl-1' AND superseded_at IS NULL"
    ).fetchone()
    details = json.loads(row["details"])
    details.update(
        escrow_required=False, escrow_notice_required=True, escrow_notice_conditional=True, escrow_policies=[]
    )
    flood_escrow.conn.execute(
        "UPDATE determination SET details = ? WHERE determination_id = ?",
        (json.dumps(details), row["determination_id"]),
    )
    text = render("N-07", n07_data(flood_escrow, APP, REQUEST)).text
    assert "Federal law may require" in text and "If we notify you" in text
    assert "Federal law requires us to escrow" not in text
    send_flood_notice(flood_escrow, APP, by="u-officer", method="us_mail", credit_request_id=REQUEST)
    assert condition_state(flood_escrow, APP, "DL-29") == "met"
    details.update(escrow_required=True, escrow_notice_conditional=False)
    flood_escrow.conn.execute(
        "UPDATE determination SET details = ? WHERE determination_id = ?",
        (json.dumps(details), row["determination_id"]),
    )
    assert condition_state(flood_escrow, APP, "DL-29") == "met"
    send_flood_escrow_notice(flood_escrow, APP, by="u-officer", method="us_mail", credit_request_id=REQUEST)
    assert len(events_of(flood_escrow, APP, "notice_sent:N-07")) == 1


@pytest.mark.spec("N-06", "N-07", "DL-29")
def test_flood_escrow_partial_pair_rolls_back(flood_escrow, monkeypatch):
    real_send = disclosures.send_notice

    def fail_second(rt, app, notice, **kwargs):
        if notice == "N-06":
            raise FactError("The notice failed.")
        return real_send(rt, app, notice, **kwargs)

    monkeypatch.setattr(disclosures, "send_notice", fail_second)
    with pytest.raises(FactError):
        send_flood_notice(flood_escrow, APP, by="u-officer", method="us_mail", credit_request_id=REQUEST)
    assert not events_of(flood_escrow, APP, "notice_sent:N-07")
    assert (
        flood_escrow.conn.execute("SELECT count(*) FROM communication WHERE application_id = ?", (APP,)).fetchone()[0]
        == 0
    )


@pytest.mark.spec("DL-29")
def test_flood_escrow_unknown_other_credit_request_cannot_be_cleared(flood_escrow):
    now = flood_escrow.clock.now().isoformat()
    flood_escrow.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES ('OTHER-R', ?, ?, 'u')",
        (APP, now),
    )
    flood_escrow.conn.execute("INSERT INTO collateral (id, created_at, created_by) VALUES ('OTHER-C', ?, 'u')", (now,))
    flood_escrow.conn.execute(
        "INSERT INTO collateral_link (id, credit_request_id, collateral_id, created_at, created_by)"
        " VALUES ('OTHER-L', 'OTHER-R', 'OTHER-C', ?, 'u')",
        (now,),
    )
    send_flood_notice(flood_escrow, APP, by="u-officer", method="us_mail", credit_request_id=REQUEST)
    assert condition_state(flood_escrow, APP, "DL-29") == "open"


@pytest.mark.spec("DL-29")
def test_flood_escrow_each_credit_request_needs_its_own_pair(flood_escrow):
    now = flood_escrow.clock.now().isoformat()
    flood_escrow.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES ('OTHER-R', ?, ?, 'u')",
        (APP, now),
    )
    flood_escrow.conn.execute(
        "INSERT INTO collateral_link (id, credit_request_id, collateral_id, created_at, created_by)"
        " VALUES ('OTHER-L', 'OTHER-R', 's06-col-1', ?, 'u')",
        (now,),
    )
    original = flood_escrow.conn.execute(
        "SELECT outcome, details FROM determination WHERE rule_id = 'AR-16' AND subject_id = 's06-cl-1'"
        " AND superseded_at IS NULL"
    ).fetchone()
    flood_escrow.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, evaluated_at)"
        " VALUES ('AR-16', '1', 'collateral_link', 'OTHER-L', ?, ?, ?)",
        (original["outcome"], original["details"], now),
    )
    send_flood_notice(flood_escrow, APP, by="u-officer", method="us_mail", credit_request_id=REQUEST)
    assert condition_state(flood_escrow, APP, "DL-29") == "open"
    send_flood_notice(flood_escrow, APP, by="u-officer", method="us_mail", credit_request_id="OTHER-R")
    assert condition_state(flood_escrow, APP, "DL-29") == "met"


@pytest.mark.spec("N-06", "N-07", "DL-29")
def test_flood_escrow_permanent_exception_sends_only_hazard_notice(flood_escrow):
    row = flood_escrow.conn.execute(
        "SELECT determination_id, details FROM determination WHERE rule_id = 'AR-16'"
        " AND subject_id = 's06-cl-1' AND superseded_at IS NULL"
    ).fetchone()
    details = json.loads(row["details"])
    details.update(
        escrow_required=False, escrow_notice_required=False, escrow_notice_conditional=False, escrow_policies=[]
    )
    flood_escrow.conn.execute(
        "UPDATE determination SET details = ? WHERE determination_id = ?",
        (json.dumps(details), row["determination_id"]),
    )
    send_flood_notice(flood_escrow, APP, by="u-officer", method="us_mail", credit_request_id=REQUEST)
    assert len(events_of(flood_escrow, APP, "notice_sent:N-06")) == 1
    assert not events_of(flood_escrow, APP, "notice_sent:N-07")
    assert condition_state(flood_escrow, APP, "DL-29") == "not_applicable"

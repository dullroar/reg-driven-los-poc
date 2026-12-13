"""Regulation X counseling timing through a local public-API fixture."""

import pytest

from tests.api.respa_fixture import attest_home

APP = "s01-app-1"
CREDIT = "s01-cr-1"
RECIPIENT = "s01-party-1"
OFFICER = "u-officer"
BASE = f"/applications/{APP}/credit-requests/{CREDIT}"


def put(api, path, payload):
    response = api.post(path, payload, OFFICER)
    assert response.status_code == 200, response.text
    return response.json()


def document(api, name):
    return put(api, "/documents", {"document_type": "other", "source": name})["document_id"]


def coverage(api):
    attest_home(api, APP, CREDIT, "s01-cl-1", "s01-col-1", OFFICER, "2027-02-22")


def trigger(api, received_at="2027-02-22T10:00:00-06:00", office_dates=None):
    office_dates = office_dates or ["2027-02-23", "2027-02-24", "2027-02-25", "2027-02-26"]
    return put(
        api,
        f"{BASE}/respa-counseling-triggers",
        {
            "trigger_kind": "sufficient_information",
            "received_at": received_at,
            "received_by": "lender",
            "evidence_document_id": document(api, "Synthetic loan-information receipt"),
            "calendar_document_id": document(api, "Synthetic office-open calendar for February"),
            "calendar_through": office_dates[-1],
            "office_open_dates": office_dates,
        },
    )["event_id"]


def duty(api, credit=CREDIT):
    response = api.get(f"/applications/{APP}/deadlines", OFFICER)
    assert response.status_code == 200, response.text
    return next(
        row for row in response.json()["legal"] if row["deadline_rule_id"] == "DL-35" and row["subject_id"] == credit
    )


def delivery(api, trigger_id, occurred, *, simulated=False, recipient=RECIPIENT, acquired="2027-02-22"):
    return {
        "trigger_event_id": trigger_id,
        "recipient_party_id": recipient,
        "provided_at": occurred,
        "delivery_method": "in_person",
        "list_document_id": document(api, "Synthetic approved-agency list for testing"),
        "delivery_document_id": document(api, "Synthetic list provision receipt"),
        "source_kind": "simulation" if simulated else "cfpb_website",
        "source_acquired_on": acquired,
    }


@pytest.mark.spec("DL-35", "N-14", "227")
@pytest.mark.operation("respa.record_counseling_trigger", "respa.record_counseling_provision")
def test_respa_counseling_uses_its_own_trigger_and_simulation_never_completes_the_duty(api):
    received = trigger(api)
    coverage(api)
    row = duty(api)
    assert row["subject_id"] == CREDIT
    assert str(row["due_at"]).startswith("2027-02-25")
    tasks_url = f"/applications/{APP}/tasks"
    task_ref = f"DL-35:{received}"
    assert any(t["ref"] == task_ref for t in api.get(tasks_url, OFFICER).json()["items"])
    simulated = delivery(api, received, "2027-02-24T10:00:00-06:00", simulated=True)
    put(api, f"{BASE}/respa-counseling-provisions", simulated)
    assert duty(api)["status"] != "met"
    actual = delivery(api, received, "2027-02-24T10:30:00-06:00")
    act = put(api, f"{BASE}/respa-counseling-provisions", actual)
    assert duty(api)["status"] == "met"
    assert duty(api)["satisfied_by_event_id"] == act["event_id"]
    assert not any(t["ref"] == task_ref for t in api.get(tasks_url, OFFICER).json()["items"])


@pytest.mark.spec("DL-35")
def test_respa_counseling_late_and_wrong_party_do_not_clear_original_occurrence(api):
    coverage(api)
    received = trigger(api)
    wrong = delivery(api, received, "2027-02-24T10:00:00-06:00", recipient="wrong-party")
    assert api.post(f"{BASE}/respa-counseling-provisions", wrong, OFFICER).status_code == 422
    late = delivery(api, received, "2027-02-26T10:00:00-06:00")
    put(api, f"{BASE}/respa-counseling-provisions", late)
    assert duty(api)["status"] == "missed"
    response = api.get(f"/applications/{APP}/regimes", "u-exam")
    assert response.status_code == 200, response.text
    (respa,) = [row for row in response.json()["regimes"] if row["regime_id"] == "respa"]
    assert respa["mark"] == "out_of_compliance"
    assert any(row["rule"] == "DL-35" and row["subject_id"] == CREDIT for row in respa["reasons"])


@pytest.mark.spec("DL-35", "N-14")
def test_respa_counseling_source_30_days_old_is_allowed_and_31_is_not(api):
    coverage(api)
    received = trigger(api)
    old = delivery(api, received, "2027-02-24T10:00:00-06:00", acquired="2027-01-24")
    assert api.post(f"{BASE}/respa-counseling-provisions", old, OFFICER).status_code == 422
    exact = delivery(api, received, "2027-02-24T10:00:00-06:00", acquired="2027-01-25")
    put(api, f"{BASE}/respa-counseling-provisions", exact)
    assert duty(api)["status"] == "met"


@pytest.mark.spec("DL-35", "227")
def test_respa_counseling_exempt_agricultural_request_does_not_inherit_home_duty(api):
    coverage(api)
    req = put(
        api,
        f"/applications/{APP}/credit-requests",
        {
            "facts": {"requested_amount": "125000.00", "credit_form": "closed_end", "product_id": "operating_line"},
            "purposes": [
                {"use_of_proceeds": "operating_inputs", "amount": "125000.00", "purpose_class": "agricultural"}
            ],
        },
    )["credit_request_id"]
    put(api, f"/applications/{APP}/determinations/run", {})
    put(
        api,
        f"/applications/{APP}/credit-requests/{req}/respa-counseling-triggers",
        {
            "trigger_kind": "application",
            "received_at": "2027-03-01T08:00:00-06:00",
            "received_by": "lender",
            "evidence_document_id": document(api, "Synthetic agricultural request"),
            "calendar_document_id": document(api, "Synthetic office schedule"),
            "calendar_through": "2027-03-04",
            "office_open_dates": ["2027-03-02", "2027-03-03", "2027-03-04"],
        },
    )
    assert duty(api, req)["status"] == "not_applicable"


@pytest.mark.spec("DL-35")
@pytest.mark.parametrize(
    ("when", "expected"),
    [
        ("2027-03-03T11:00:00-06:00", "not_applicable"),
        ("2027-03-05T11:00:00-06:00", "missed"),
    ],
)
def test_respa_counseling_withdrawal_only_excuses_the_early_occurrence(api, when, expected):
    clock = api.post("/clock", {"now": when}, "u-admin")
    assert clock.status_code == 200, clock.text
    coverage(api)
    trigger(api, "2027-03-01T10:00:00-06:00", ["2027-03-02", "2027-03-03", "2027-03-04", "2027-03-05"])
    put(api, f"/applications/{APP}/withdraw", {})
    assert duty(api)["status"] == expected


@pytest.mark.operation("respa.preview_counseling_summary")
@pytest.mark.spec("N-14")
def test_respa_counseling_preview_is_fictional_and_does_not_touch_the_occurrence(api):
    coverage(api)
    trigger(api)
    before = duty(api)
    response = api.get(f"{BASE}/respa-counseling-summary", "u-exam")
    assert response.status_code == 200, response.text
    content = response.json()
    assert content["mode"] == "simulation" and content["content"].count("(fictional)") == 10
    assert content["content"].strip().endswith("This is not the official form.")
    assert duty(api) == before


def record_real_event(api, event_type, occurred, payload):
    from datetime import datetime
    from pathlib import Path
    from zoneinfo import ZoneInfo

    from los.catalog import load_catalog
    from los.clock import FixedClock
    from los.db.connection import connect
    from los.runtime import runtime_for
    from los.workflow.events import record_event

    reference = Path(__file__).resolve().parents[2] / "data" / "reference"
    conn = connect(api.db)
    try:
        rt = runtime_for(
            conn,
            load_catalog(reference),
            FixedClock(datetime(2027, 3, 5, 11, tzinfo=ZoneInfo("America/Chicago"))),
            reference,
        )
        return record_event(
            rt, APP, event_type, by=OFFICER, occurred_at=datetime.fromisoformat(occurred), payload=payload
        ).event_id
    finally:
        conn.close()


@pytest.mark.spec("AT-50")
@pytest.mark.parametrize(
    ("day", "expected"),
    [
        ("2027-03-01T11:00:00-06:00", "not_applicable"),
        ("2027-03-04T11:00:00-06:00", "missed"),
    ],
)
def test_respa_counseling_friday_calendar_early_late_denial_at50(api, day, expected):
    assert api.post("/clock", {"now": "2027-03-05T11:00:00-06:00"}, "u-admin").status_code == 200
    coverage(api)
    event = trigger(api, "2027-02-26T10:00:00-06:00", ["2027-03-01", "2027-03-02", "2027-03-03"])
    original = duty(api)
    assert original["trigger_event_id"] == event and original["subject_id"] == CREDIT
    assert original["due_at"].startswith("2027-03-03") and original["status"] == "missed"
    record_real_event(api, "EV-10", day, {"decision": "deny", "affected_request_ids": [CREDIT]})
    assert duty(api)["status"] == expected


@pytest.mark.spec("DL-35")
@pytest.mark.parametrize("terminal", ["EV-10", "EV-12"])
def test_respa_counseling_real_terminal_and_reversal_keep_original_history(api, terminal):
    assert api.post("/clock", {"now": "2027-03-05T11:00:00-06:00"}, "u-admin").status_code == 200
    coverage(api)
    first = trigger(api, "2027-02-26T10:00:00-06:00", ["2027-03-01", "2027-03-02", "2027-03-03"])
    payload = {"affected_request_ids": [CREDIT]}
    if terminal == "EV-10":
        payload["decision"] = "deny"
    record_real_event(api, terminal, "2027-03-01T11:00:00-06:00", payload)
    original = duty(api)
    assert original["trigger_event_id"] == first and original["status"] == "not_applicable"
    reversal = record_real_event(api, "committee_decision_made", "2027-03-02T11:00:00-06:00", {"upheld": False})
    legal = api.get(f"/applications/{APP}/deadlines", OFFICER).json()["legal"]
    rows = [r for r in legal if r["deadline_rule_id"] == "DL-35" and r["subject_id"] == CREDIT]
    assert next(r for r in rows if r["deadline_id"] == original["deadline_id"])["status"] == "not_applicable"
    if terminal == "EV-10":
        assert any(r["trigger_event_id"] == reversal and r["status"] == "open" and r["due_at"] is None for r in rows)
    else:
        assert not any(r["trigger_event_id"] == reversal for r in rows)


@pytest.mark.spec("DL-35", "227")
def test_respa_counseling_no_list_stays_open_through_the_due_day(api):
    coverage(api)
    trigger(api, "2027-02-26T10:00:00-06:00", ["2027-03-01", "2027-03-02", "2027-03-03"])
    assert duty(api)["status"] == "open"
    assert api.post("/clock", {"now": "2027-03-03T23:59:00-06:00"}, "u-admin").status_code == 200
    assert duty(api)["status"] == "open"
    assert api.post("/clock", {"now": "2027-03-04T00:01:00-06:00"}, "u-admin").status_code == 200
    assert duty(api)["status"] == "open"  # Stored row does not refresh just because time passed.
    assert api.post("/jobs/daily", {"today": "2027-03-04"}, "u-admin").status_code == 200
    assert duty(api)["status"] == "missed"


@pytest.mark.spec("DL-35", "227")
def test_respa_counseling_same_day_denial_stays_review_after_daily_job(api):
    assert api.post("/clock", {"now": "2027-03-05T11:00:00-06:00"}, "u-admin").status_code == 200
    coverage(api)
    trigger(api, "2027-02-26T10:00:00-06:00", ["2027-03-01", "2027-03-02", "2027-03-03"])
    record_real_event(api, "EV-10", "2027-03-03T11:00:00-06:00", {"decision": "deny", "affected_request_ids": [CREDIT]})
    assert duty(api)["status"] == "open"
    import sqlite3

    with sqlite3.connect(api.db) as conn:
        conn.execute(
            "UPDATE deadline SET due_at='2027-03-03' WHERE deadline_rule_id='DL-35' AND application_id=?", (APP,)
        )
    assert api.post("/jobs/daily", {"today": "2027-03-05"}, "u-admin").status_code == 200
    assert duty(api)["status"] == "open"
    assert api.post("/jobs/daily", {"today": "2027-03-05"}, "u-admin").status_code == 200
    assert duty(api)["status"] == "open"


@pytest.mark.spec("DL-35", "227")
def test_respa_daily_job_uses_requested_date_and_is_idempotent(api):
    import sqlite3

    assert api.post("/clock", {"now": "2027-03-05T11:00:00-06:00"}, "u-admin").status_code == 200
    coverage(api)
    trigger(api, "2027-02-26T10:00:00-06:00", ["2027-03-01", "2027-03-02", "2027-03-03"])
    with sqlite3.connect(api.db) as conn:
        conn.execute("UPDATE deadline SET status='open' WHERE deadline_rule_id='DL-35' AND application_id=?", (APP,))
    first = api.post("/jobs/daily", {"today": "2027-03-02"}, "u-admin")
    assert first.status_code == 200, first.text
    assert duty(api)["status"] == "open"
    later = api.post("/jobs/daily", {"today": "2027-03-04"}, "u-admin")
    assert later.status_code == 200, later.text
    assert duty(api)["status"] == "missed"
    again = api.post("/jobs/daily", {"today": "2027-03-04"}, "u-admin")
    assert again.status_code == 200, again.text
    assert again.json()["missed"] == 0

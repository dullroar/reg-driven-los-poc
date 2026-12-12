"""The compliance mark operations over HTTP, with no screen."""

import sqlite3
from contextlib import closing

import pytest

import los.workflow.events  # noqa: F401 - registers the event type loader before the fixture loads the data

OFFICER = "u-officer"
EXAMINER = "u-exam"
APPRAISER = "u-appraiser"
APPLICATION = "s01-app-1"
STATUS = f"/applications/{APPLICATION}/regimes"
DASHBOARD = "/regimes/dashboard"
MARKS = {"out_of_compliance", "attention", "in_compliance", "not_applicable"}


def run(api) -> None:
    response = api.post(f"/applications/{APPLICATION}/determinations/run", {}, OFFICER)
    assert response.status_code == 200, response.text


def by_regime(api, user: str = OFFICER) -> dict:
    response = api.get(STATUS, user)
    assert response.status_code == 200, response.text
    return {item["regime_id"]: item for item in response.json()["regimes"]}


@pytest.mark.operation("regimes.status")
def test_status_gives_each_regime_with_its_mark_and_reasons(api):
    run(api)
    found = by_regime(api)
    assert len(found) == 15
    assert "respa" in found
    assert next(iter(found)) == "reg_z_trid"
    for item in found.values():
        assert item["mark"] in MARKS
        assert item["label"] and item["short_label"] and item["regulator"] and item["citation"]
        assert item["reasons"]
        for reason in item["reasons"]:
            assert reason["rule"] and reason["subject"] and reason["text"] and reason["citation"]


@pytest.mark.operation("regimes.status")
def test_a_missed_legal_deadline_is_red_and_names_the_deadline(api):
    run(api)
    with closing(sqlite3.connect(api.db)) as conn, conn:
        event_id = conn.execute("SELECT event_id FROM event WHERE application_id = ?", (APPLICATION,)).fetchone()[0]
        conn.execute(
            "INSERT INTO deadline (application_id, deadline_rule_id, trigger_event_id, subject_id, due_at, status,"
            " class, note, created_at) VALUES (?, 'DL-09', ?, ?, '2027-02-01', 'missed', 'M', '', '2027-02-02')",
            (APPLICATION, event_id, APPLICATION),
        )
    item = by_regime(api, EXAMINER)["ecoa"]
    assert item["mark"] == "out_of_compliance"
    assert item["reasons"][0]["rule"] == "DL-09"


@pytest.mark.operation("regimes.status")
def test_status_refusals(api):
    assert api.get("/applications/none/regimes", OFFICER).status_code == 404
    assert api.get(STATUS).status_code == 401
    assert api.get(STATUS, APPRAISER).status_code == 403


@pytest.mark.operation("regimes.status", "regimes.dashboard")
@pytest.mark.parametrize(
    "role",
    [
        "loan_officer",
        "customer_service_rep",
        "underwriter",
        "approver",
        "closer",
        "funding_authorizer",
        "funding_releaser",
        "compliance",
        "administrator",
        "examiner",
    ],
)
def test_each_staff_role_and_the_examiner_read_the_marks(api, user_with, role):
    user = user_with(role)
    assert api.get(STATUS, user).status_code == 200
    assert api.get(DASHBOARD, user).status_code == 200


@pytest.mark.operation("regimes.dashboard")
def test_dashboard_has_a_row_for_each_application_and_counts(api):
    run(api)
    response = api.get(DASHBOARD, EXAMINER)
    assert response.status_code == 200, response.text
    data = response.json()
    applications = api.get("/applications", OFFICER).json()["items"]
    assert [row["application_id"] for row in data["items"]] == [a["application_id"] for a in applications]
    row = data["items"][0]
    assert row["principal_applicant"] == applications[0]["principal_applicant"]
    assert row["status"] == applications[0]["status"]
    assert {"application_number", "assigned_officer"} <= set(row)
    assert [item["regime_id"] for item in data["regimes"]] == list(by_regime(api))
    assert row["marks"] == {key: item["mark"] for key, item in by_regime(api).items()}
    for regime_id, counts in data["counts"].items():
        assert set(counts) == MARKS
        assert sum(counts.values()) == len(data["items"]), regime_id


@pytest.mark.operation("regimes.dashboard")
def test_dashboard_filters(api):
    run(api)
    every = api.get(DASHBOARD, OFFICER).json()["items"]
    problems = api.get(DASHBOARD, OFFICER, only="problems").json()["items"]
    bad = {"out_of_compliance", "attention"}
    assert problems == [row for row in every if bad & set(row["marks"].values())]

    status = every[0]["status"]
    kept = api.get(DASHBOARD, OFFICER, status=status).json()["items"]
    assert kept == [row for row in every if row["status"] == status]
    assert api.get(DASHBOARD, OFFICER, status="booked").json()["items"] == []
    assert api.get(DASHBOARD, OFFICER, assigned_to="me").json()["items"] == []

    one = api.get(DASHBOARD, OFFICER, regime="hvcre", only="problems").json()
    assert [item["regime_id"] for item in one["regimes"]] == ["hvcre"]
    assert set(one["counts"]) == {"hvcre"}
    assert all(set(row["marks"]) == {"hvcre"} and row["marks"]["hvcre"] in bad for row in one["items"])


@pytest.mark.operation("regimes.dashboard")
def test_dashboard_refusals(api):
    assert api.get(DASHBOARD, OFFICER, only="none").status_code == 400
    assert api.get(DASHBOARD, OFFICER, regime="none").status_code == 400
    assert api.get(DASHBOARD, APPRAISER).status_code == 403
    assert api.get(DASHBOARD).status_code == 401

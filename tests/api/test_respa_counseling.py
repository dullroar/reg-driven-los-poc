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


def duty(api):
    response = api.get(f"/applications/{APP}/deadlines", OFFICER)
    assert response.status_code == 200, response.text
    return next(row for row in response.json()["legal"] if row["deadline_rule_id"] == "DL-35")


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
    simulated = delivery(api, received, "2027-02-24T10:00:00-06:00", simulated=True)
    put(api, f"{BASE}/respa-counseling-provisions", simulated)
    assert duty(api)["status"] != "met"
    actual = delivery(api, received, "2027-02-24T10:30:00-06:00")
    act = put(api, f"{BASE}/respa-counseling-provisions", actual)
    assert duty(api)["status"] == "met"
    assert duty(api)["satisfied_by_event_id"] == act["event_id"]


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

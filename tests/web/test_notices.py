"""The notice screens: the list, the preview, send, the stored text and the receipt."""

import re

import pytest

import los.deadlines.notice_clocks  # noqa: F401
import los.workflow.events  # noqa: F401 - registers the loader of the event types before the fixture loads the data
from los.operations import open_session
from los.workflow.events import record_event
from tests.web.conftest import sign_in

OFFICER = "u-officer"
APP = "/applications/s01-app-1"
PARTY = "s01-party-1"


@pytest.fixture
def officer(client, db_path):
    sign_in(client, OFFICER)
    assert client.post(f"{APP}/determinations/run").status_code == 303
    with open_session(db_path) as rt:
        record_event(rt, "s01-app-1", "EV-03", by=OFFICER)
    return client


def send(client, method="us_mail"):
    return client.post(f"{APP}/notices/N-03/send", data={"recipient_party_id": PARTY, "method": method})


def test_the_list_offers_preview_and_send(officer):
    page = officer.get(f"{APP}/notices")
    assert page.status_code == 200
    assert "N-03" in page.text and "Preview" in page.text and "Send" in page.text


def test_send_n03_and_read_the_stored_text(officer):
    preview = officer.get(f"{APP}/notices/N-03/preview")
    assert preview.status_code == 200
    assert '<pre class="notice-text">' in preview.text
    sent = send(officer)
    assert sent.status_code == 303
    stored = officer.get(sent.headers["location"])
    assert stored.status_code == 200
    assert '<pre class="notice-text">' in stored.text
    assert "Data snapshot" in stored.text


def test_record_a_receipt(officer):
    location = send(officer).headers["location"]
    done = officer.post(f"{location}/receipt", data={"received_on": "2027-03-02", "evidence": "presumed"})
    assert done.status_code == 303
    page = officer.get(location).text
    assert "2027-03-02" in page
    assert re.search(r"\(Presumed\)", page)
    assert "Record the receipt" not in page


def test_a_refusal_shows_its_message(officer):
    refused = send(officer, method="electronic")
    assert refused.status_code == 403
    assert 'role="alert"' in refused.text
    assert "Traceback" not in refused.text
    assert officer.get("/communications/none").status_code == 404

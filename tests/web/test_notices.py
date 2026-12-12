"""The notice screens: the list, the preview, send, the stored text and the receipt."""

import re

import pytest

import los.deadlines.notice_clocks  # noqa: F401
import los.workflow.events  # noqa: F401 - registers the loader of the event types before the fixture loads the data
from los.operations import open_session
from los.operations.registry import Outcome
from los.web.routes import notices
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
    assert "Simulated notice. Demonstration use only." in preview.text
    assert "Simulated notice. Demonstration use only." in stored.text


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


def test_score_notice_rows_keep_the_displayed_request_and_recipient(officer, monkeypatch):
    original = notices.operate
    calls = []

    def operate(request, name, **kwargs):
        if name == "notices.applicable":
            items = [
                {
                    "notice_id": notice,
                    "title": "Score notice",
                    "citation": "",
                    "deadline_rule_id": "DL-30",
                    "due_at": None,
                    "status": "open",
                    "sent_count": 0,
                    "credit_request_id": request_id,
                    "recipient_party_id": party,
                    "recipient_name": person,
                }
                for notice, request_id, party, person in (("N-12", "R1", "P1", "Alex"), ("N-13", "R2", "P2", "Bailey"))
            ]
            return Outcome(200, {"items": items, "sent": []})
        if name == "notices.preview":
            calls.append((name, kwargs["query"]))
            return Outcome(200, {"template_version": "2", "text": "Preview text"})
        if name == "notices.send":
            calls.append((name, kwargs["body"]))
            return Outcome(200, {"communication_ids": ["C1"]})
        return original(request, name, **kwargs)

    monkeypatch.setattr(notices, "operate", operate)
    page = officer.get(f"{APP}/notices").text
    assert "For Alex" in page and "For Bailey" in page
    assert "N-13/preview?credit_request_id=R2&amp;recipient_party_id=P2" in page
    row = next(row for row in re.findall(r"<tr>.*?</tr>", page, re.S) if "For Bailey" in row)
    assert 'name="credit_request_id" value="R2"' in row
    assert 'name="recipient_party_id" value="P2"' in row
    assert 'value="oral"' not in row
    assert officer.get(f"{APP}/notices/N-13/preview?credit_request_id=R2&recipient_party_id=P2").status_code == 200
    assert (
        officer.post(
            f"{APP}/notices/N-13/send",
            data={"credit_request_id": "R2", "recipient_party_id": "P2", "method": "us_mail"},
        ).status_code
        == 303
    )
    assert calls == [
        ("notices.preview", {"credit_request_id": "R2", "recipient_party_id": "P2"}),
        ("notices.send", {"credit_request_id": "R2", "recipient_party_id": "P2", "method": "us_mail"}),
    ]


def test_disclosure_preview_shows_content_and_keeps_credit_request(officer, monkeypatch):
    original = notices.operate
    calls = []

    def operate(request, name, **kwargs):
        if name == "notices.preview":
            calls.append(kwargs["query"])
            return Outcome(200, {"template_version": "1", "text": "Example", "data_snapshot": {"loan_amount": "100"}})
        if name == "notices.send":
            calls.append(kwargs["body"])
            return Outcome(200, {"communication_ids": ["C1"]})
        return original(request, name, **kwargs)

    monkeypatch.setattr(notices, "operate", operate)
    page = officer.get(f"{APP}/notices/N-08-LE/preview?credit_request_id=R1")
    assert "Loan amount" in page.text and "100" in page.text
    assert "content" in page.text and "official layout" in page.text
    assert (
        officer.post(
            f"{APP}/notices/N-08-LE/send",
            data={"credit_request_id": "R1", "recipient_party_id": PARTY, "method": "us_mail"},
        ).status_code
        == 303
    )
    assert calls == [
        {"credit_request_id": "R1"},
        {"credit_request_id": "R1", "recipient_party_id": PARTY, "method": "us_mail"},
    ]


def test_disclosure_list_offers_credit_request_for_preview_and_send(officer, monkeypatch):
    original = notices.operate

    def operate(request, name, **kwargs):
        if name == "notices.applicable":
            return Outcome(
                200,
                {
                    "items": [
                        {
                            "notice_id": "N-08-LE",
                            "title": "Loan Estimate",
                            "citation": "",
                            "deadline_rule_id": "DL-01",
                            "due_at": None,
                            "status": "open",
                            "sent_count": 0,
                        }
                    ],
                    "sent": [],
                },
            )
        return original(request, name, **kwargs)

    monkeypatch.setattr(notices, "operate", operate)
    page = officer.get(f"{APP}/notices")
    row = next(row for row in re.findall(r"<tr>.*?</tr>", page.text, re.S) if "N-08-LE" in row)
    assert row.count('name="credit_request_id"') == 2
    assert 'method="get"' in row


@pytest.mark.parametrize(("notice_id", "can_record"), [("N-01", True), ("N-03", False)])
def test_only_n01_copy_offers_receipt(officer, monkeypatch, notice_id, can_record):
    original = notices.operate

    def operate(request, name, **kwargs):
        if name == "notices.communication":
            return Outcome(
                200,
                {
                    "application_id": "s01-app-1",
                    "communication_id": "C1",
                    "notice_id": notice_id,
                    "recipient_party_id": PARTY,
                    "is_copy": True,
                    "method": "us_mail",
                    "template_version": "1",
                    "sent_at": "2027-03-01T10:00:00-06:00",
                    "received_at": None,
                    "receipt_basis": None,
                    "content_sha256": "hash",
                    "content": "Notice",
                    "data_snapshot": {},
                },
            )
        return original(request, name, **kwargs)

    monkeypatch.setattr(notices, "operate", operate)
    page = officer.get("/communications/C1")
    assert page.status_code == 200
    assert ("Record the receipt" in page.text) is can_record

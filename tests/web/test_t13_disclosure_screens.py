"""Disclosure navigation keeps the selected credit request."""

from los.operations.registry import Outcome
from los.web.routes import notices
from tests.web.conftest import sign_in


def test_disclosure_tolerance_and_closing_navigation(client, monkeypatch):
    sign_in(client, "u-closer")
    original = notices.operate
    calls = []

    def operate(request, name, **kwargs):
        if name == "trid.tolerance_preview":
            calls.append((name, kwargs["path"]))
            return Outcome(
                200,
                {
                    "status": "computed",
                    "basis": "consummation",
                    "result": {
                        "zero_excess": "12.00",
                        "group_excess": "0.00",
                        "credit_excess": "0.00",
                        "refund": "12.00",
                    },
                },
            )
        if name == "trid.send_closing_disclosure":
            calls.append((name, kwargs["path"]))
            return Outcome(200, {"communication_ids": ["C1"]})
        return original(request, name, **kwargs)

    monkeypatch.setattr(notices, "operate", operate)
    url = "/applications/s01-app-1/disclosures/s01-cr-1"
    page = client.get(url)
    assert page.status_code == 200
    assert "12.00 USD" in page.text and "Refund" in page.text
    assert "N-08-LE/preview?credit_request_id=s01-cr-1" in page.text
    assert "N-08-CD/preview?credit_request_id=s01-cr-1" in page.text
    assert "official layout" in page.text
    assert client.post(url + "/send", data={"method": "in_person"}).status_code == 303
    assert calls[-1] == (
        "trid.send_closing_disclosure",
        {"application_id": "s01-app-1", "credit_request_id": "s01-cr-1"},
    )


def test_closing_disclosure_preview_shows_cash_to_close_comparison(client, monkeypatch):
    sign_in(client, "u-closer")
    original = notices.operate

    def operate(request, name, **kwargs):
        if name == "notices.preview":
            assert kwargs["query"]["credit_request_id"] == "s01-cr-1"
            return Outcome(
                200,
                {
                    "template_version": "1",
                    "text": "Closing Disclosure",
                    "data_snapshot": {
                        "cash_to_close_comparison": {"estimated": "1200.00", "final": "1350.00", "change": "150.00"}
                    },
                },
            )
        return original(request, name, **kwargs)

    monkeypatch.setattr(notices, "operate", operate)
    page = client.get("/applications/s01-app-1/notices/N-08-CD/preview?credit_request_id=s01-cr-1")
    assert page.status_code == 200
    assert "Cash to close comparison" in page.text
    assert all(amount in page.text for amount in ("1,200.00", "1,350.00", "150.00"))
    assert "/applications/s01-app-1/disclosures/s01-cr-1" in page.text


def test_disclosure_page_lists_only_sent_copies_for_the_selected_request(client, monkeypatch):
    sign_in(client, "u-closer")
    original = notices.operate

    def operate(request, name, **kwargs):
        if name == "trid.tolerance_preview":
            return Outcome(200, {"status": "review", "basis": "consummation", "result": None})
        if name == "notices.applicable":
            return Outcome(
                200,
                {
                    "items": [],
                    "sent": [
                        {
                            "notice_id": "N-08-CD",
                            "communication_id": "same",
                            "recipient_name": "Person",
                            "sent_at": None,
                        },
                        {
                            "notice_id": "N-08-CD",
                            "communication_id": "other",
                            "recipient_name": "Person",
                            "sent_at": None,
                        },
                    ],
                },
            )
        if name == "notices.communication":
            identifier = kwargs["path"]["communication_id"]
            return Outcome(
                200, {"data_snapshot": {"credit_request_id": "s01-cr-1" if identifier == "same" else "other"}}
            )
        return original(request, name, **kwargs)

    monkeypatch.setattr(notices, "operate", operate)
    page = client.get("/applications/s01-app-1/disclosures/s01-cr-1")
    assert "/communications/same" in page.text
    assert "/communications/other" not in page.text

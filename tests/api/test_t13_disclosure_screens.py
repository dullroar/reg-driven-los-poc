"""Request and role boundaries for the closing disclosure screen."""

from types import SimpleNamespace

import pytest


@pytest.mark.operation("trid.send_closing_disclosure")
def test_closing_disclosure_send_is_scoped_and_does_not_open_general_notices(api, monkeypatch):
    from los.operations import notices

    calls = []
    monkeypatch.setattr(notices, "check_applies", lambda *args: None)
    monkeypatch.setattr(
        notices.content, "n08_cd_data", lambda *args: {"closing_disclosure": {}, "cash_to_close_comparison": {}}
    )
    monkeypatch.setattr(
        notices.disclosures, "send_closing_disclosure", lambda rt, app, **kw: calls.append((app, kw)) or ["sent"]
    )
    path = "/applications/s01-app-1/credit-requests/s01-cr-1/closing-disclosure/send"
    assert api.post(path, {"method": "in_person"}, "u-officer").status_code == 403
    assert (
        api.post(
            "/applications/s01-app-1/notices/N-03/send",
            {"recipient_party_id": "s01-party-1", "method": "in_person"},
            "u-closer",
        ).status_code
        == 403
    )
    response = api.post(path, {"method": "in_person"}, "u-closer")
    assert response.status_code == 200, response.text
    assert calls[0][1]["credit_request_id"] == "s01-cr-1"
    assert api.post(path.replace("s01-cr-1", "wrong-request"), {"method": "in_person"}, "u-closer").status_code in (
        400,
        422,
    )
    assert len(calls) == 1


@pytest.mark.operation("trid.send_closing_disclosure")
def test_closing_disclosure_does_not_send_a_summary_without_settlement_evidence(api, monkeypatch):
    from los.operations import notices

    monkeypatch.setattr(notices, "check_applies", lambda *args: None)
    monkeypatch.setattr(notices.content, "n08_cd_data", lambda *args: {"summary_line": "Example"})
    response = api.post(
        "/applications/s01-app-1/credit-requests/s01-cr-1/closing-disclosure/send", {"method": "in_person"}, "u-closer"
    )
    assert response.status_code == 422
    assert "settlement and comparison evidence" in response.text


@pytest.mark.operation("notices.preview", "trid.tolerance_preview")
def test_closing_disclosure_preview_and_tolerance_use_selected_request(api, monkeypatch):
    from los.operations import notices

    seen = []
    monkeypatch.setattr(
        notices.content, "n08_cd_data", lambda rt, app, request: seen.append(request) or {"credit_request_id": request}
    )
    # The notice registry retains its original callable; replace that entry for this test.
    kind = notices.NOTICES["N-08-CD"]
    monkeypatch.setitem(
        notices.NOTICES, "N-08-CD", notices.NoticeKind(notices.content.n08_cd_data, kind.send, kind.stops)
    )
    monkeypatch.setattr(
        notices,
        "render",
        lambda notice, data: SimpleNamespace(template_version="1", text="Example", data_snapshot=data),
    )
    response = api.get("/applications/s01-app-1/notices/N-08-CD/preview", "u-closer", credit_request_id="s01-cr-1")
    assert response.status_code == 200, response.text
    assert seen == ["s01-cr-1"]
    assert api.get("/applications/s01-app-1/trid/tolerance/s01-cr-1", "u-closer").status_code == 200

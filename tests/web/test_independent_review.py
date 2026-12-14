"""The request-scoped review screen uses the signed-in role and operation."""

import asyncio
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from los.web.app import create_app
from tests.web.conftest import REFERENCE_DIR, sign_in
from tests.web.test_applications import REQUEST, _new_application, _post_ok


@pytest.fixture
def review_case(client, user_with):
    officer = user_with("loan_officer", without="examiner")
    sign_in(client, officer)
    application = _new_application(client)
    base = f"/applications/{application}"
    _post_ok(client, f"{base}/credit-requests/new", REQUEST)
    page = client.get(base)
    request_id = page.text.split("/e/credit_request/", 1)[1].split('"', 1)[0]
    assigned = client.post(
        f"/api/v1/applications/{application}/assignment",
        headers={"X-LOS-User": officer},
        json={"assigned_officer_user_id": officer},
    )
    assert assigned.status_code == 200, assigned.text
    return client, application, request_id, officer


def _review(_rt, _application, _credit_request, role):
    view = {"kind": role, "summary": "Review is limited."}
    if role == "loan_officer":
        view["actions"] = [{"category": "do", "actor": "loan_officer", "text": "Review <record>.", "link_id": "elig"}]
        view["findings"] = [{"rule_id": "HIDDEN-FINDING"}]
    else:
        view["findings"] = [
            {
                "domain": "elig",
                "rule_id": "ELIG-COVERAGE",
                "outcome": "review_required",
                "citation": "12 CFR 613.3000(b)",
                "evidence_ref": "ref-evidence",
                "source_version": "ref-v1",
                "fact": {"field": "/transaction_date", "value": "2026-06-01"},
            }
        ]
        view["comparisons"] = []
        view["actions"] = [{"text": "HIDDEN-ACTION"}]
    return {
        "availability": "available",
        "review": {
            "role": role,
            "view": view,
            "operational_state": "hold",
            "domains": [{"domain": "elig", "state": "missing_proof", "reason": "not_built"}],
        },
    }


def test_role_filter_rejects_wrong_view_without_rendering_it(monkeypatch):
    from los.web.routes import compliance_file

    rendered = {}

    def fake_render(_request, _template, **context):
        rendered.update(context)
        return SimpleNamespace(headers={})

    monkeypatch.setattr(
        compliance_file,
        "operate",
        lambda *_args, **_kwargs: SimpleNamespace(ok=True, data=_review(None, None, None, "examiner")),
    )
    monkeypatch.setattr(compliance_file, "render", fake_render)
    page = asyncio.run(compliance_file.independent_review_page(None, "app", "request", {"roles": ["loan_officer"]}))
    assert rendered["availability"] == "unavailable"
    assert rendered["response"] is None
    assert page.headers["Cache-Control"] == "no-store"


def test_request_link_and_role_views(review_case, user_with, monkeypatch):
    client, application, request_id, _ = review_case
    import los.operations.compliance_review as operation

    monkeypatch.setattr(operation, "review", _review)
    url = f"/applications/{application}/credit-requests/{request_id}/compliance-review"
    assert f'href="{url}"' in client.get(f"/applications/{application}").text
    officer = client.get(url)
    assert officer.status_code == 200
    assert officer.headers["cache-control"] == "no-store"
    assert "Review &lt;record&gt;." in officer.text
    assert "HIDDEN-FINDING" not in officer.text
    assert "Findings and evidence" not in officer.text
    sign_in(client, user_with("examiner", without="loan_officer"))
    assert f'href="{url}"' in client.get(f"/applications/{application}/compliance-file").text
    examiner = client.get(url)
    assert examiner.status_code == 200
    assert "ELIG-COVERAGE" in examiner.text and "ref-evidence" in examiner.text
    assert "Missing proof" in examiner.text
    assert "HIDDEN-ACTION" not in examiner.text


def test_auth_assignment_and_cross_role_are_enforced(review_case, user_with, monkeypatch, db_path):
    client, application, request_id, officer = review_case
    import los.operations.compliance_review as operation

    monkeypatch.setattr(operation, "review", _review)
    url = f"/applications/{application}/credit-requests/{request_id}/compliance-review"
    anonymous = TestClient(create_app(db_path, REFERENCE_DIR), follow_redirects=False)
    assert anonymous.get(url).status_code == 303
    sign_in(client, user_with("underwriter", without="examiner"))
    assert client.get(url).status_code == 403
    other_officer = "u-officer2" if officer == "u-officer" else "u-officer"
    sign_in(client, other_officer)
    assert client.get(url).status_code == 403
    for suffix in ("", "/compliance-file"):
        page = client.get(f"/applications/{application}{suffix}")
        assert page.status_code == 200
        assert f'href="{url}"' not in page.text
    sign_in(client, officer)
    other_url = f"/applications/{application}/credit-requests/not-this-request/compliance-review"
    assert client.get(other_url).status_code == 404
    monkeypatch.setattr(operation, "review", lambda *_args: _review(None, None, None, "examiner"))
    response = client.get(url)
    assert response.status_code == 200
    assert "independent review is unavailable" in response.text
    assert "ref-evidence" not in response.text


@pytest.mark.parametrize(
    "availability, phrase",
    [
        ("stale", "review is stale"),
        ("unavailable", "review is unavailable"),
    ],
)
def test_unavailable_and_stale_are_visible(review_case, monkeypatch, availability, phrase):
    client, application, request_id, _ = review_case
    import los.operations.compliance_review as operation

    monkeypatch.setattr(operation, "review", lambda *_args: {"availability": availability})
    result = client.get(f"/applications/{application}/credit-requests/{request_id}/compliance-review")
    assert result.status_code == 200
    assert phrase in result.text

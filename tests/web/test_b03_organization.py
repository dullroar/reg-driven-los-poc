"""Office selection is explicit and visible on the application screens."""

from tests.web.conftest import sign_in
from tests.web.test_applications import _new_application


def test_organization_office_screen_assignment_and_list(client, user_with):
    sign_in(client, user_with("loan_officer"))
    officer = client
    app = _new_application(officer)
    before = officer.get(f"/applications/{app}")
    assert "Office: Not recorded" in before.text
    assert "Example Main Office" in before.text
    posted = officer.post(
        f"/applications/{app}/organization", data={"office": "demo-originating-institution|demo-originating-office"}
    )
    assert posted.status_code == 303, posted.text
    assert "Office: Example Main Office" in officer.get(f"/applications/{app}").text
    assert "Example Main Office" in officer.get("/applications").text


def test_organization_office_examiner_reads_but_cannot_assign(client, user_with):
    sign_in(client, user_with("loan_officer"))
    app = _new_application(client)
    client.post(
        f"/applications/{app}/organization", data={"office": "demo-originating-institution|demo-originating-office"}
    )
    sign_in(client, user_with("examiner"))
    page = client.get(f"/applications/{app}")
    assert "Office: Example Main Office" in page.text
    assert 'name="office"' not in page.text
    refused = client.post(
        f"/applications/{app}/organization", data={"office": "demo-other-institution|demo-other-office"}
    )
    assert refused.status_code == 403

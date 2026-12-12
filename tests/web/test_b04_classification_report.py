"""The booked-principal report is read-only and visible to oversight roles."""

from tests.web.conftest import sign_in


def test_examiner_can_read_the_booked_classification_report(client, user_with):
    sign_in(client, user_with("examiner"))
    index = client.get("/reports")
    assert 'href="/reports/classification"' in index.text
    response = client.get("/reports/classification")
    assert response.status_code == 200, response.text
    assert "Original booked principal by activity" in response.text
    assert "Unclassified" in response.text
    assert "not current exposure" in response.text
    main = response.text.split('<main id="content">', 1)[1]
    assert 'method="post"' not in main


def test_classification_report_access_uses_its_read_role(client, user_with):
    admin = user_with("administrator")
    sign_in(client, admin)
    assert client.get("/api/v1/reports/classification", headers={"X-LOS-User": admin}).status_code == 403
    assert client.get("/reports/classification").status_code == 403

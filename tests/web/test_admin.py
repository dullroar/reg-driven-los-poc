"""The administration screens: parameters with two users, the clock, the daily job, delegations and users."""

import pytest

from los.db.connection import connect
from tests.web.conftest import sign_in

ADMIN = "u-admin"
ADMIN2 = "u-admin2"
PARAMETER = "prompt_decision_notice_days"
BASE = f"/admin/parameters/{PARAMETER}"


@pytest.fixture
def admin(client, db_path):
    conn = connect(db_path)
    try:
        conn.execute(
            "INSERT INTO app_user (user_id, display_name, roles) VALUES (?, 'Second Admin', '[\"administrator\"]')",
            (ADMIN2,),
        )
        conn.commit()
    finally:
        conn.close()
    sign_in(client, ADMIN)
    return client


def value_in_force(client) -> str:
    page = client.get("/admin/parameters").text
    row = page.split(f'href="{BASE}">', 1)[1].split("</tr>", 1)[0]
    return row.split("<td>")[1].split("</td>")[0]


def propose(client, value="45", day="2027-04-01"):
    data = {"new_value": value, "effective_from": day, "source": "Board decision 7"}
    return client.post(f"{BASE}/propose", data=data)


def change_id(client) -> str:
    """The ID of the proposed change. The page of the proposer has no button to approve it."""
    conn = connect(client.app.state.db_path)
    try:
        row = conn.execute("SELECT change_id FROM parameter_change WHERE parameter = ?", (PARAMETER,)).fetchone()
    finally:
        conn.close()
    return str(row["change_id"])


def test_a_change_by_one_user_alone_is_refused(admin):
    assert propose(admin).status_code == 303
    page = admin.get(BASE).text
    assert "/changes/" not in page and "Another Administrator must approve." in page
    approve = admin.post(f"{BASE}/changes/{change_id(admin)}/approve")
    assert approve.status_code == 403
    assert 'role="alert"' in approve.text
    assert "Traceback" not in approve.text
    assert value_in_force(admin) == "30"


def test_a_change_by_two_users_takes_effect_on_its_date(admin):
    assert propose(admin).status_code == 303
    cid = change_id(admin)
    sign_in(admin, ADMIN2)
    assert f"/changes/{cid}/approve" in admin.get(BASE).text
    assert admin.post(f"{BASE}/changes/{cid}/approve").status_code == 303
    assert value_in_force(admin) == "30"
    sign_in(admin, ADMIN)
    assert admin.post("/admin/clock", data={"action": "set", "date": "2027-04-02", "time": "09:00"}).status_code == 303
    assert value_in_force(admin) == "45"
    history = admin.get(BASE).text
    assert ">Approved<" in history and ">30<" in history and ">45<" in history


def test_a_bad_value_shows_the_message_at_the_same_page(admin):
    response = propose(admin, value="not a number")
    assert response.status_code in (403, 422)
    assert 'class="error"' in response.text
    assert "Traceback" not in response.text


def test_advance_the_clock_and_see_the_date_in_the_header(admin):
    before = admin.get("/admin").text
    assert "2027-03-01" in before
    assert admin.post("/admin/clock", data={"action": "advance", "days": "3"}).status_code == 303
    after = admin.get("/admin")
    assert "date: 2027-03-04" in after.text or "demonstration date: 2027-03-04" in after.text
    assert admin.post("/admin/clock", data={"action": "clear"}).status_code == 303
    assert "demonstration date" not in admin.get("/admin").text


def test_the_clock_needs_one_field(admin):
    response = admin.post("/admin/clock", data={"action": "advance", "days": "x"})
    assert response.status_code == 400
    assert 'class="error"' in response.text


def test_run_the_daily_job_shows_the_summary(admin):
    response = admin.post("/admin/jobs/daily")
    assert response.status_code == 200
    assert "daily-summary" in response.text and "Missed legal deadlines" in response.text
    assert "HMDA year-end policy reviews needed" in response.text


def test_delegations_and_users_pages(admin):
    assert admin.get("/admin/delegations").status_code == 200
    users = admin.get("/admin/users")
    assert users.status_code == 200 and ADMIN in users.text
    assert admin.get("/admin/parameters/no_such_parameter").status_code == 404


def test_a_loan_officer_is_refused_the_clock(client):
    sign_in(client, "u-officer")
    response = client.post("/admin/clock", data={"action": "advance", "days": "1"})
    assert response.status_code == 403
    assert "Traceback" not in response.text

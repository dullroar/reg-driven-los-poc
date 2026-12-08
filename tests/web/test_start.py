"""Tests of the start page: a person chooses a job role with one click."""

import re

import pytest

from tests.web.conftest import sign_in

JOB_ROLES = ["loan-officer", "customer-service-rep", "underwriter", "appraiser", "compliance", "examiner"]
LABELS = [
    "Loan Officer",
    "Customer Service Representative",
    "Credit Analyst",
    "Appraiser",
    "Compliance Specialist",
    "Examiner",
]


def tile(html: str, role: str) -> str:
    """The HTML of one tile."""
    found = re.search(rf'<section class="tile" data-role="{role}">.*?</section>', html, re.DOTALL)
    assert found, f"no tile for {role}"
    return found.group(0)


def buttons(html: str) -> list[tuple[str, str]]:
    """Each sign-in button as `(user_id, text)`."""
    return re.findall(r'<button type="submit" name="user_id" value="([^"]+)">([^<]+)</button>', html)


def test_the_start_page_needs_no_sign_in(client):
    page = client.get("/start")
    assert page.status_code == 200
    assert "The product is a demonstration." in page.text
    assert "The data is fictional, and nothing here is legal advice." in page.text
    assert "Demonstration date: 2027-03-01" in page.text


def test_the_six_job_roles_come_in_order_with_a_job_aid_link(client):
    html = client.get("/start").text
    assert re.findall(r'<section class="tile" data-role="([^"]+)">', html) == JOB_ROLES
    for role, label in zip(JOB_ROLES, LABELS, strict=True):
        part = tile(html, role)
        assert f"<h2>{label}</h2>" in part
        assert "Read the job aid" in part
        assert 'method="post" action="/sign-in"' in part


def test_a_role_with_two_users_gives_a_choice(client):
    part = tile(client.get("/start").text, "loan-officer")
    assert buttons(part) == [("u-officer", "Start as Olivia Oakridge"), ("u-officer2", "Start as Oscar Orchard")]


def test_each_other_user_has_a_button(client):
    html = client.get("/start").text
    other = html.split("<h2>Other roles</h2>")[1]
    assert {user for user, _text in buttons(other)} == {
        "u-appr1",
        "u-appr2",
        "u-closer",
        "u-fauth",
        "u-frel",
        "u-admin",
    }
    listed = {user for user, _text in buttons(html)}
    users = client.get("/api/v1/users").json()["items"]
    assert listed == {item["user_id"] for item in users}


@pytest.mark.parametrize(("role", "label"), list(zip(JOB_ROLES, LABELS, strict=True)))
def test_one_click_on_a_tile_shows_the_home_page_of_the_role(client, role, label):
    user_id, text = buttons(tile(client.get("/start").text, role))[0]
    response = client.post("/sign-in", data={"user_id": user_id})
    assert response.status_code == 303
    page = client.get(response.headers["location"])
    assert page.status_code == 200
    assert f"Welcome, {text.removeprefix('Start as ')}" in page.text
    assert f"Your role: {label}." in page.text


@pytest.mark.parametrize("role", [*JOB_ROLES, "approver", "funding-releaser"])
def test_the_address_of_a_role_shows_that_tile_alone(client, role):
    page = client.get(f"/start/{role}")
    assert page.status_code == 200
    assert re.findall(r'<section class="tile" data-role="([^"]+)">', page.text) == [role]
    assert buttons(page.text)
    assert "Other roles" not in page.text


@pytest.mark.parametrize("role", ["nobody", "loan_officer"])
def test_an_unknown_role_address_is_404(client, role):
    assert client.get(f"/start/{role}").status_code == 404


@pytest.mark.parametrize("path", ["/", "/applications", "/spec"])
def test_a_page_sends_a_person_with_no_sign_in_to_the_start_page(client, path):
    response = client.get(path)
    assert response.status_code == 303
    assert response.headers["location"] == "/start"


def test_sign_out_goes_to_the_start_page(client):
    sign_in(client, "u-officer")
    assert client.post("/sign-out").headers["location"] == "/start"


def test_the_sign_in_page_links_to_the_start_page(client):
    page = client.get("/sign-in")
    assert page.status_code == 200
    assert 'href="/start"' in page.text

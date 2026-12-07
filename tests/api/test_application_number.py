"""The application number that a person can read (F-12, requirement 001)."""

import re

import pytest
from fastapi.testclient import TestClient

import los.services.intake  # noqa: F401 - registers the loader of the event types before the fixture loads the data
from los.api.app import create_api_app
from los.db.connection import connect

from .conftest import REFERENCE_DIR, Api

OFFICER = "u-officer"
UNDERWRITER = "u-uw1"
FORM = re.compile(r"A-\d{4}-\d{4}")


def create(api, **body) -> str:
    response = api.post("/applications", {"channel": "in_person", **body}, OFFICER)
    assert response.status_code == 200, response.text
    return response.json()["application_id"]


def items(api, **query) -> list[dict]:
    response = api.get("/applications", OFFICER, **query)
    assert response.status_code == 200, response.text
    return response.json()["items"]


def numbers(api) -> dict[str, str]:
    return {item["application_id"]: item["application_number"] for item in items(api)}


def number_of(api, application_id: str) -> str:
    response = api.get(f"/applications/{application_id}", OFFICER)
    assert response.status_code == 200, response.text
    return response.json()["application_number"]


@pytest.mark.spec("001")
@pytest.mark.operation("applications.list", "applications.get")
def test_each_seed_application_gets_a_number_in_the_order_of_the_ids(api):
    found = numbers(api)
    assert found
    assert all(FORM.fullmatch(number) for number in found.values()), found
    in_id_order = [found[application_id] for application_id in sorted(found)]
    assert in_id_order == sorted(in_id_order)
    assert len(set(in_id_order)) == len(in_id_order)
    assert {number_of(api, application_id) for application_id in found} == set(found.values())
    # A second start does not number an application again.
    again = Api(TestClient(create_api_app(api.db, REFERENCE_DIR)), api.db)
    assert numbers(again) == found


@pytest.mark.spec("001")
@pytest.mark.operation("applications.list")
def test_the_same_seed_gives_the_same_numbers(api, db_path, tmp_path):
    copy = tmp_path / "copy.sqlite3"
    source, target = connect(db_path), connect(copy)
    try:
        source.backup(target)  # the same load, before the first start
    finally:
        source.close()
        target.close()
    other = Api(TestClient(create_api_app(copy, REFERENCE_DIR)), copy)
    assert numbers(api) == numbers(other)


@pytest.mark.spec("001")
@pytest.mark.operation("applications.create", "applications.get")
def test_a_new_application_gets_the_next_number_of_the_year_of_the_clock(api):
    last = max(number for number in numbers(api).values() if number.startswith("A-2027-"))
    # The year comes from the clock, not from the receipt time that the user gives.
    application_id = create(api, received_at="2026-12-30T10:00:00-06:00")
    number = number_of(api, application_id)
    assert number == f"A-2027-{int(last[-4:]) + 1:04d}"
    assert len(application_id) == 32  # the ID does not change


@pytest.mark.spec("001")
@pytest.mark.operation("applications.create", "applications.list")
def test_the_count_starts_again_in_each_year(api):
    numbers(api)  # the first start numbers the seed
    conn = connect(api.db)
    try:
        conn.execute("UPDATE app_setting SET value = '2028-01-03T09:00:00-06:00' WHERE key = 'demo_now'")
    finally:
        conn.close()
    first, second = create(api), create(api)
    found = numbers(api)
    assert (found[first], found[second]) == ("A-2028-0001", "A-2028-0002")


@pytest.mark.spec("001")
@pytest.mark.operation("applications.create", "applications.list")
def test_two_applications_never_get_the_same_number(api):
    made = [create(api) for _ in range(25)]
    found = numbers(api)
    assert len(set(found.values())) == len(found)
    sequence = [int(found[application_id][-4:]) for application_id in made]
    assert sequence == list(range(sequence[0], sequence[0] + len(made)))


@pytest.mark.operation("applications.list")
def test_the_list_filters_by_number(api):
    application_id = create(api)
    create(api)
    number = numbers(api)[application_id]
    assert [item["application_id"] for item in items(api, number=number)] == [application_id]
    assert [item["application_id"] for item in items(api, number=f" {number.lower()} ")] == [application_id]
    assert items(api, number="A-2027-9999") == []
    assert items(api, number=number[:-1]) == []


@pytest.mark.spec("001", "F-3")
@pytest.mark.operation("facts.record")
@pytest.mark.parametrize("source", ["staff_observed", "system_derived"])
def test_a_user_cannot_change_the_number(api, source):
    application_id = create(api)
    before = number_of(api, application_id)
    body = {"values": {"application_number": "A-2027-9999"}, "source": source, "change_reason": "Test."}
    response = api.post(f"/entities/application/{application_id}/facts", body, UNDERWRITER)
    assert response.status_code == 422, response.text
    assert number_of(api, application_id) == before

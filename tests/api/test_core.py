"""The operations of step h01-api-core over HTTP, with no screen."""

import json
import subprocess
import sys

import pytest

from los.operations import all_operations

CLI = "import sys; from los.cli import main; sys.exit(main(sys.argv[1:]))"
pytestmark = pytest.mark.operation("system.health", "system.about", "system.operations", "users.list", "users.get")


def test_health(api):
    response = api.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_about(api):
    data = api.get("/about").json()
    assert data["institution_name"] == "Demonstration Farm Credit, ACA"
    assert data["clock_is_fixed"] is True
    assert data["now"].startswith("2027-03-01T09:00")


def test_operations_list_and_openapi_agree(api):
    items = api.get("/operations").json()["items"]
    names = {item["name"] for item in items}
    assert names == {op.name for op in all_operations()}
    assert {"system.health", "users.get", "clock.set"} <= names
    paths = api.client.get("/api/v1/openapi.json").json()["paths"]
    ids = {method["operationId"] for entry in paths.values() for method in entry.values()}
    assert names <= ids
    assert api.client.get("/docs").status_code == 404


def test_users_list_and_get(api):
    items = api.get("/users").json()["items"]
    assert any(item["user_id"] == "u-officer" and item["roles"] == ["loan_officer"] for item in items)
    one = api.get("/users/u-admin").json()
    assert one["roles"] == ["administrator"]


def test_users_get_missing_is_404(api):
    response = api.get("/users/nobody")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


@pytest.mark.operation("clock.set")
def test_clock_set_by_officer_is_403(api, user_with):
    response = api.post("/clock", {"advance_days": 1}, user=user_with("loan_officer"))
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "role"


@pytest.mark.operation("clock.set")
def test_clock_set_by_administrator_moves_time(api, user_with):
    admin = user_with("administrator")
    assert api.post("/clock", {"advance_days": 2}, user=admin).status_code == 200
    assert api.get("/about").json()["now"].startswith("2027-03-03T09:00")
    response = api.post("/clock", {"now": "2028-01-05T10:30:00-06:00"}, user=admin)
    assert response.status_code == 200
    assert api.get("/about").json()["now"].startswith("2028-01-05T10:30")
    assert api.post("/clock", {"clear": True}, user=admin).json()["clock_is_fixed"] is False
    assert api.get("/about").json()["clock_is_fixed"] is False


@pytest.mark.operation("clock.set")
def test_clock_set_needs_exactly_one_field(api, user_with):
    admin = user_with("administrator")
    both = api.post("/clock", {"advance_days": 1, "clear": True}, user=admin)
    assert both.status_code == 400
    assert both.json()["error"]["code"] == "bad_request"
    assert api.post("/clock", {}, user=admin).status_code == 400
    assert api.post("/clock", {"now": "not a time"}, user=admin).status_code == 422


@pytest.mark.operation("clock.set")
def test_clock_set_without_user_is_401(api):
    response = api.post("/clock", {"clear": True})
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "no_user"


@pytest.mark.operation("clock.set")
def test_float_in_body_is_400(api, user_with):
    response = api.client.post(
        "/api/v1/clock", content='{"advance_days": 1.5}', headers={"X-LOS-User": user_with("administrator")}
    )
    assert response.status_code == 400


def test_headless_app_has_no_web_module():
    code = (
        "import sys; import los.api.app as a; a.create_api_app(); "
        "print(any(m.startswith('los.web') for m in sys.modules))"
    )
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert done.stdout.strip() == "False"


def test_command_api_call_prints_status_200(db_path):
    done = subprocess.run(
        [sys.executable, "-c", CLI, "api", "call", "system.health", "--db", str(db_path)],
        capture_output=True,
        text=True,
    )
    assert done.returncode == 0, done.stderr
    assert json.loads(done.stdout)["status"] == 200

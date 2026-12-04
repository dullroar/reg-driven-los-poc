"""Tests of the web shell: sign-in, cookie, roles, health, static file and the API on the same port."""

from typing import Annotated

from fastapi import Depends
from fastapi.testclient import TestClient

from los.web.app import create_app
from los.web.deps import require_role
from tests.web.conftest import REFERENCE_DIR, sign_in


def test_sign_in_redirect(client):
    response = client.get("/")
    assert response.status_code == 303
    assert response.headers["location"] == "/sign-in"


def test_sign_in_page_lists_users(client, user_with):
    page = client.get("/sign-in")
    assert page.status_code == 200
    assert "no real authentication" in page.text
    assert user_with("loan_officer") in page.text


def test_sign_in_and_landing(client, user_with):
    user_id = user_with("loan_officer")
    assert sign_in(client, user_id).status_code == 303
    page = client.get("/")
    assert page.status_code == 200
    assert "demonstration date" in page.text
    assert "Proof of concept. Not legal advice. Demonstration data only." in page.text


def test_unknown_user_is_refused(client):
    response = sign_in(client, "nobody-here")
    assert response.status_code == 404
    assert "Traceback" not in response.text


def test_tampered_cookie_is_refused(client, user_with):
    sign_in(client, user_with("loan_officer"))
    client.cookies.clear()
    client.cookies.set("los_user", f"{user_with('administrator')}.0000")
    assert client.get("/").status_code == 303


def test_sign_out(client, user_with):
    sign_in(client, user_with("loan_officer"))
    client.post("/sign-out")
    assert client.get("/").status_code == 303


def test_require_role_gives_403(db_path, user_with):
    app = create_app(db_path, REFERENCE_DIR)

    @app.get("/only-admin")
    async def only_admin(_user: Annotated[dict, Depends(require_role("no_such_role"))]):
        return {"ok": True}

    client = TestClient(app, follow_redirects=False)
    sign_in(client, user_with("loan_officer"))
    assert client.get("/only-admin").status_code == 403


def test_healthz(client):
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_static_file(client):
    response = client.get("/static/los.css")
    assert response.status_code == 200
    assert "prefers-color-scheme" in response.text


def test_api_on_same_application(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

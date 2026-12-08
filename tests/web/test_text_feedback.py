"""The text test of the feedback pages (screen standard)."""

import pytest

from tests.web.conftest import sign_in
from tests.web.screen_text import screen_problems

FORM = {"kind": "idea", "did": "I opened an application.", "expected": "A note.", "happened": "No note."}


@pytest.mark.parametrize("user", [None, "u-officer", "u-exam", "u-appraiser"])
def test_the_form_passes_the_text_test(client, user):
    if user:
        sign_in(client, user)
    page = client.get("/feedback?from=%2Fhelp")
    assert page.status_code == 200, page.text
    assert screen_problems(page.text) == []


def test_a_refused_save_passes_the_text_test(client):
    sign_in(client, "u-officer")
    page = client.post("/feedback", data={"page": "/help"})
    assert page.status_code == 422
    assert screen_problems(page.text) == []


def test_the_list_passes_the_text_test(client, user_with):
    sign_in(client, user_with("administrator"))
    empty = client.get("/feedback/list")
    assert empty.status_code == 200, empty.text
    assert screen_problems(empty.text) == []
    sign_in(client, "u-officer")
    created = client.post("/applications/new", data={"v_channel": "in_person"})
    assert created.status_code == 303, created.text
    client.post("/feedback", data={**FORM, "page": created.headers["location"]})
    sign_in(client, user_with("administrator"))
    page = client.get("/feedback/list")
    assert "Open the page" in page.text
    assert screen_problems(page.text) == []

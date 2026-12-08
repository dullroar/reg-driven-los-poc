"""The feedback link, the form and the list of feedback (step h02-feedback)."""

import csv
import html
import io
import re

import pytest

from tests.web.conftest import sign_in

THANKS = "Thank you. Your feedback is recorded."
FORM = {"kind": "problem", "page": "/help", "did": "I opened Help.", "expected": "", "happened": "Zoë saw no aid."}


def _footer_link(page_text: str) -> str:
    found = re.search(r'<footer.*?<a href="([^"]+)">Give feedback</a>', page_text, re.DOTALL)
    assert found, page_text
    return html.unescape(found.group(1))


@pytest.mark.parametrize("path", ["/start", "/sign-in", "/help"])
def test_each_page_has_the_link_in_the_footer(client, path):
    page = client.get(path)
    assert _footer_link(page.text) == f"/feedback?from={path.replace('/', '%2F')}"


def test_the_form_knows_the_page_and_its_query(client):
    sign_in(client, "u-officer")
    link = _footer_link(client.get("/help?x=1&y=2").text)
    form = client.get(link)
    assert form.status_code == 200, form.text
    assert '<input type="hidden" name="page" value="/help?x=1&amp;y=2">' in form.text
    for name in ("kind", "did", "expected", "happened"):
        assert f'name="{name}"' in form.text
    assert "Do not type the personal data of a real person." in form.text


@pytest.mark.parametrize(
    "address", ["https://example.org/x", "//example.org/x", "/\\example.org", "javascript:alert(1)", ""]
)
def test_the_form_never_points_to_another_host(client, address):
    sign_in(client, "u-officer")
    form = client.get("/feedback", params={"from": address})
    value = re.search(r'name="page" value="([^"]*)"', form.text).group(1)
    assert value.startswith("/") and not value.startswith(("//", "/\\")), value
    saved = client.post("/feedback", data={**FORM, "page": address})
    assert saved.status_code == 303
    location = saved.headers["location"]
    assert location.startswith("/") and not location.startswith(("//", "/%5C")), location


@pytest.mark.parametrize("user", ["u-officer", "u-exam", "u-appraiser"])
def test_after_the_save_the_person_goes_back_with_the_message(client, user):
    sign_in(client, user)
    saved = client.post("/feedback", data=FORM)
    assert (saved.status_code, saved.headers["location"]) == (303, "/help")
    assert THANKS in client.get("/help").text
    assert THANKS not in client.get("/help").text


def test_a_refused_save_keeps_the_texts(client):
    sign_in(client, "u-officer")
    page = client.post("/feedback", data={**FORM, "kind": ""})
    assert page.status_code == 422
    assert "I opened Help." in page.text
    assert 'name="page" value="/help"' in page.text
    empty = client.post("/feedback", data={**FORM, "did": "", "happened": ""})
    assert empty.status_code == 422
    assert "Write one text or more." in empty.text


def test_a_person_with_no_role_is_told_to_choose_one(client):
    page = client.get("/feedback?from=%2Fhelp")
    assert page.status_code == 200
    assert 'href="/start"' in page.text
    assert "<textarea" not in page.text


def test_the_list_and_the_file(client, user_with):
    sign_in(client, "u-exam")
    client.post("/feedback", data={**FORM, "did": "=1+1", "expected": 'A "quote", a comma\nand a line.'})
    sign_in(client, user_with("administrator"))
    page = client.get("/feedback/list")
    assert page.status_code == 200, page.text
    assert "Zoë saw no aid." in page.text
    assert '<a href="/help">' in page.text
    assert '<a href="/feedback/download">Download as a CSV file</a>' in page.text
    assert '<a href="/feedback/list">Feedback</a>' in page.text
    download = client.get("/feedback/download")
    assert download.status_code == 200
    assert download.headers["content-type"] == "text/csv; charset=utf-8"
    assert download.headers["content-disposition"] == 'attachment; filename="feedback.csv"'
    rows = list(csv.reader(io.StringIO(download.content.decode("utf-8"), newline="")))
    assert len(rows) == 2
    record = dict(zip(rows[0], rows[1], strict=True))
    assert record["What the product did"] == "Zoë saw no aid."
    assert record["Page"] == "/help"
    assert record["Kind"] == "Problem"
    assert record["Roles"] == "Examiner"
    # A spreadsheet must not read a text of a tester as a formula.
    assert record["What the person did"] == "'=1+1"
    assert record["What the person expected"].startswith('A "quote", a comma')


@pytest.mark.parametrize("path", ["/feedback/list", "/feedback/download"])
def test_another_role_cannot_read_the_feedback(client, path):
    sign_in(client, "u-officer")
    assert client.get(path).status_code == 403
    assert "/feedback/list" not in client.get("/").text

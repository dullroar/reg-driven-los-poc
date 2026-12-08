"""Tests of the help pages: the job aids as pages, with their images."""

import pytest
from fastapi.testclient import TestClient

from los.web.app import create_app
from tests.web.conftest import REFERENCE_DIR, sign_in

IMAGE = b"\x89PNG\r\n\x1a\nnot-a-real-image"
AID = """# Job Aid: Loan Officer

The data is fictional. Nothing here is legal advice.

![The home page](images/loan-officer/01-home.png)

<script>alert(1)</script>
"""


@pytest.fixture
def docs_dir(tmp_path):
    folder = tmp_path / "job-aids"
    (folder / "images" / "loan-officer").mkdir(parents=True)
    (folder / "Job Aid-Loan Officer.md").write_text(AID, encoding="utf-8")
    (folder / "Job Aid-Other Roles.md").write_text("# Job Aid: Other Roles\n", encoding="utf-8")
    (folder / "notes.md").write_text("Not a job aid.\n", encoding="utf-8")
    (folder / "images" / "loan-officer" / "01-home.png").write_bytes(IMAGE)
    (tmp_path / "secret.md").write_text("secret\n", encoding="utf-8")
    (tmp_path / "secret.png").write_bytes(b"secret")
    (folder / "images" / "link.png").symlink_to(tmp_path / "secret.png")
    (folder / "Job Aid-Link.md").symlink_to(tmp_path / "secret.md")
    return folder


@pytest.fixture
def help_client(db_path, docs_dir, monkeypatch) -> TestClient:
    monkeypatch.setenv("LOS_DOCS_DIR", str(docs_dir))
    return TestClient(create_app(db_path, REFERENCE_DIR), follow_redirects=False)


def test_help_lists_the_job_aids_with_no_sign_in(help_client):
    page = help_client.get("/help")
    assert page.status_code == 200
    assert '<a href="/help/loan-officer">Loan Officer</a>' in page.text
    assert '<a href="/help/other-roles">Other Roles</a>' in page.text
    assert "notes" not in page.text
    assert "/help/link" not in page.text


def test_one_job_aid_is_a_page_with_its_images(help_client):
    page = help_client.get("/help/loan-officer")
    assert page.status_code == 200
    assert "<h1>Job Aid: Loan Officer</h1>" in page.text
    assert 'src="images/loan-officer/01-home.png"' in page.text
    assert "<script>alert" not in page.text
    image = help_client.get("/help/images/loan-officer/01-home.png")
    assert image.status_code == 200
    assert image.headers["content-type"] == "image/png"
    assert image.content == IMAGE


@pytest.mark.parametrize(
    "path",
    [
        "/help/nothing",
        "/help/link",
        "/help/..%2Fsecret",
        "/help/%2E%2E%2Fsecret.md",
        "/help/notes",
        "/help/images/..%2F..%2Fsecret.png",
        "/help/images/%2E%2E/%2E%2E/secret.png",
        "/help/images/..%2FJob%20Aid-Loan%20Officer.md",
        "/help/images/%2Fetc%2Fhostname",
        "/help/images/link.png",
        "/help/images/loan-officer",
        "/help/images/loan-officer/%00.png",
    ],
)
def test_help_refuses_a_path_outside_the_folder(help_client, path):
    response = help_client.get(path)
    assert response.status_code == 404
    assert "secret" not in response.text


def test_help_with_no_job_aid_says_so(db_path, tmp_path, monkeypatch):
    monkeypatch.setenv("LOS_DOCS_DIR", str(tmp_path / "absent"))
    client = TestClient(create_app(db_path, REFERENCE_DIR), follow_redirects=False)
    page = client.get("/help")
    assert page.status_code == 200
    assert "There is no job aid yet." in page.text


def test_the_default_folder_is_below_the_working_folder(db_path, docs_dir, tmp_path, monkeypatch):
    monkeypatch.delenv("LOS_DOCS_DIR", raising=False)
    (tmp_path / "docs").mkdir()
    docs_dir.rename(tmp_path / "docs" / "job-aids")
    monkeypatch.chdir(tmp_path)
    client = TestClient(create_app(db_path, REFERENCE_DIR), follow_redirects=False)
    assert "/help/loan-officer" in client.get("/help").text


@pytest.mark.parametrize(
    ("user", "target"),
    [
        ("u-officer", "/help/loan-officer"),
        ("u-closer", "/help/other-roles"),
        ("u-uw1", "/help"),  # the folder of this test has no job aid for the Credit Analyst
        (None, "/help"),
    ],
)
def test_the_header_link_opens_the_job_aid_of_the_role(help_client, user, target):
    if user:
        sign_in(help_client, user)
    assert '<a href="/help/mine">Help</a>' in help_client.get("/help").text
    response = help_client.get("/help/mine")
    assert response.status_code == 303
    assert response.headers["location"] == target


def test_the_start_page_links_to_the_job_aid(help_client):
    assert 'href="/help/loan-officer">Read the job aid</a>' in help_client.get("/start/loan-officer").text
    assert 'href="/help">Read the job aid</a>' in help_client.get("/start/examiner").text

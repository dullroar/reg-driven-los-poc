"""The page `SAMPLE_LOAN.md`: its images are the images of the walk `sample-loan`, and its links are true."""

import json
import re
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[2]
PAGE = ROOT / "SAMPLE_LOAN.md"
WALK = ROOT / "docs" / "job-aids" / "walks" / "sample-loan.json"
IMAGES = "docs/job-aids/images/sample-loan"
NARRATIVE = "https://github.com/dullroar/compliance_poc/blob/master/sample_loan_narrative.md"
IMAGE_LINK = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)\)")
LOCAL_LINK = re.compile(r"(?<!!)\[[^\]]+\]\((?!https?://|#)([^)\s]+)\)")


def page() -> str:
    return PAGE.read_text(encoding="utf-8")


def shots() -> list[tuple[str, str]]:
    """The image path and the caption of each `shot` of the walk, in order."""
    tasks = json.loads(WALK.read_text(encoding="utf-8"))
    found = [action for task in tasks for action in task["actions"] if "shot" in action]
    return [
        (f"{IMAGES}/{number:02d}-{action['shot']}.png", action["caption"]) for number, action in enumerate(found, 1)
    ]


def test_each_image_of_the_page_is_a_file():
    links = IMAGE_LINK.findall(page())
    assert links
    for _caption, path in links:
        assert (ROOT / unquote(path)).is_file(), path


def test_the_page_shows_each_image_of_the_walk_with_its_caption():
    assert len(shots()) >= 12
    assert [(path, caption) for caption, path in IMAGE_LINK.findall(page())] == shots()


def test_each_local_link_of_the_page_is_a_file():
    links = LOCAL_LINK.findall(page())
    assert links
    for path in links:
        assert (ROOT / unquote(path.split("#")[0])).is_file(), path


def test_each_role_of_the_walk_has_a_heading_and_a_job_aid():
    text = page()
    roles = [task["title"].split(":")[0] for task in json.loads(WALK.read_text(encoding="utf-8"))]
    assert len(roles) == 8
    for role in roles:
        assert f"\n### {role}\n" in text, role
    assert len(set(re.findall(r"docs/job-aids/Job%20Aid-[^)]+\.md", text))) == 7


def test_the_page_names_the_loan_and_links_to_the_narrative():
    text = page()
    assert f"]({NARRATIVE})" in text
    for fact in ("`A-2026-0002`", "John Smith", "Mary Smith", "425,000.00 USD", "7.850 %", "240 acres", "Zone AE"):
        assert fact in text, fact
    assert "All data is fictional. Nothing here is legal advice." in text


def test_the_reader_pages_link_to_the_page():
    assert "(SAMPLE_LOAN.md)" in (ROOT / "README.md").read_text(encoding="utf-8")
    assert "(./SAMPLE_LOAN.md)" in (ROOT / "GETTING_STARTED.md").read_text(encoding="utf-8")
    assert "(../SAMPLE_LOAN.md)" in (ROOT / "docs" / "README.md").read_text(encoding="utf-8")
    assert "(../SAMPLE_LOAN.md)" in (ROOT / "docs" / "demo-script.md").read_text(encoding="utf-8")

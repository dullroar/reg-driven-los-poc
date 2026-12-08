"""Repairs of the screen text that the new-eyes audit found wrong (step r02-screen-text)."""

import re
from datetime import date
from pathlib import Path

import pytest

from los.web.missing import facts_in_words
from los.web.routes.applications import plain
from los.web.routes.compliance import _value
from los.web.routes.compliance_file import _plain

from .conftest import sign_in

WEB = Path(__file__).resolve().parents[2] / "src" / "los" / "web"
ID = "0123456789abcdef0123456789abcdef"


def _template(name: str) -> str:
    return (WEB / "templates" / name).read_text(encoding="utf-8")


# 1. A missing fact is a label and a plain name.
@pytest.mark.parametrize(
    ("stored", "shown"),
    [
        (
            "The rule cannot decide: party:Marisol T. Penrose:owns_agricultural_land is not known.",
            "The rule cannot decide. Not known: Owns agricultural land (Marisol T. Penrose).",
        ),
        (f"credit_report:{ID}:used_in_decision is not known", "Not known: Used in decision (credit report)"),
        ("collateral:a record:attached_to_real_property", "Not known: Attached to real property (collateral)"),
        (f"The decision used credit reports {ID}, {ID}. Next.", "The decision used 2 credit reports. Next."),
    ],
)
def test_a_missing_fact_shows_as_words(stored, shown):
    assert facts_in_words(stored) == shown
    assert plain(stored) == shown
    assert _plain(stored) == shown


def test_the_reports_of_a_decision_show_as_a_count():
    value = [{"credit_report_id": ID, "credit_score_ids": [ID]}]
    assert _value(value, {"type": "List"}, {}) == "1 credit report"


# 2. An outcome shows as its label.
@pytest.mark.parametrize(
    ("code", "label"),
    [("not in sfha", "Not in a special flood hazard area"), ("not hvcre", "Not HVCRE"), ("regime a", "Regime A")],
)
def test_a_reason_of_a_regime_shows_the_label_of_the_outcome(code, label):
    assert _plain(f"The outcome of AR-16 is: {code}. The regime applies.") == (
        f"The outcome of AR-16 is: {label}. The regime applies."
    )


def test_the_compliance_file_uses_the_labels_of_the_application_page():
    text = _template("compliance_file/show.html")
    assert "d.effective_outcome | words" in text
    assert "macro words" not in text


# 3. The edit page and the reason of a field use labels.
def test_the_edit_page_and_the_reason_of_a_field_have_no_technical_name(client, user_with):
    sign_in(client, user_with("loan_officer"))
    edit = client.get("/e/party/s01-party-1/edit")
    assert edit.status_code == 200
    assert "<h1>Edit Party" in edit.text
    assert "<code>s01-party-1</code>" not in edit.text
    why = client.get("/why/collateral/has_structure")
    assert why.status_code == 200
    assert "collateral.has_structure" not in why.text
    assert "| has_structure" not in why.text


# 4. The error of a notice preview is a plain sentence.
def test_the_notice_with_no_decision_says_what_is_wrong(client, user_with):
    sign_in(client, user_with("loan_officer"))
    listed = client.get("/applications")
    application_id = re.search(r'href="/applications/([^"/?]+)"', listed.text.split("<tbody>")[1])[1]
    page = client.get(f"/applications/{application_id}/notices/N-01/preview")
    assert "This notice needs a credit decision. The application has none yet." in page.text
    assert "for N-01" not in page.text


# 5. Each deadline reason names its own deadline: see `tests/api/test_new_eyes_repairs.py`. Two sends of one notice
# show their two dates in the notice table of the compliance file.
def test_each_sent_notice_line_has_its_date():
    assert "<td>{{ n.sent_at | datetime }}</td>" in _template("compliance_file/show.html")


# 6 and 7. No token "ok"; "Reasons confirmed by" only for a denial and a counteroffer.
def test_no_screen_has_the_token_ok():
    for path in (WEB / "templates").rglob("*.html"):
        assert ">ok</span>" not in path.read_text(encoding="utf-8"), path


@pytest.mark.parametrize("name", ["decision/show.html", "compliance_file/show.html"])
def test_confirmed_reasons_show_only_for_a_denial_and_a_counteroffer(name):
    line = next(line for line in _template(name).splitlines() if "Reasons confirmed by" in line)
    assert 'in ("deny", "counteroffer")' in line


# 8. The daily job gives the number 0.
def test_the_daily_job_summary_shows_zero():
    text = _template("admin/index.html")
    assert "No application" not in text


# 9. The link of a job aid to the glossary works.
def test_the_help_page_links_to_a_glossary_that_opens(client):
    aid = client.get("/help/loan-officer")
    assert "../glossary.md" not in aid.text
    assert 'href="/help/glossary' in aid.text
    glossary = client.get("/help/glossary")
    assert glossary.status_code == 200
    assert "Glossary" in glossary.text


# 11. The report to the board has its three parts.
@pytest.mark.spec("IC-6")
def test_the_board_report_has_the_three_parts(client, user_with):
    sign_in(client, user_with("compliance"))
    page = client.get("/reports/board", params={"period_start": "2027-01-01", "period_end": date(2027, 3, 1)})
    assert page.status_code == 200
    for heading in ("Overrides of determinations", "Underwriting exceptions", "Compensating controls"):
        assert heading in page.text
    assert "No compensating control is on record in this period." in page.text


# 12. A parameter change has a source, and the version shows it.
@pytest.mark.spec("IC-7")
def test_a_parameter_change_records_and_shows_its_source(client, user_with):
    sign_in(client, user_with("administrator"))
    path = "/admin/parameters/prompt_decision_notice_days"
    page = client.get(path)
    assert 'name="source"' in page.text
    assert "Loaded from the reference data" in page.text
    body = {"new_value": "25", "effective_from": "2027-04-01", "source": "Board decision 7"}
    assert client.post(f"{path}/propose", data=body).status_code == 303
    assert "Board decision 7" in client.get(path).text


# 13. A label is above its box.
def test_the_decision_forms_put_each_item_on_its_own_line():
    css = (WEB / "static" / "decision.css").read_text(encoding="utf-8")
    assert re.search(r"form\.stack, form\.stack fieldset, \.terms-block \{ display: grid;", css)

"""The render function: strict values, the version line, the snapshot, and the content of N-02 and N-03."""

import pytest

from los.errors import FactError
from los.notices.render import appraisal_notice_data, incomplete_notice_data, render


@pytest.mark.spec("N-02")
def test_n02_has_every_required_content_item(rt):
    data = incomplete_notice_data(rt, ["Tax return for 2026", "Proof of insurance"])
    text = render("N-02", data).text
    assert "- Tax return for 2026" in text  # the information needed
    assert "- Proof of insurance" in text
    assert "within 30 days" in text  # the period comes from the parameter incomplete_cure_days
    assert "no further consideration" in text  # the result of not giving the information
    assert "Demonstration Farm Credit, ACA" in text


@pytest.mark.spec("N-02")
def test_n02_needs_at_least_one_item(rt):
    with pytest.raises(FactError):
        incomplete_notice_data(rt, ["  "])


@pytest.mark.spec("N-03")
def test_n03_has_every_required_content_item(rt):
    text = render("N-03", appraisal_notice_data(rt)).text
    assert "right to a copy of all written appraisals" in text
    assert "Regulation Z" in text
    assert "higher-priced mortgage loan" in text


@pytest.mark.spec("N-03")
def test_a_missing_value_fails_the_render():
    with pytest.raises(FactError, match="cure_days"):
        render("N-02", {"creditor_name": "X", "items_needed": ["a"]})


@pytest.mark.spec("N-02")
def test_version_line_gives_version_and_is_not_printed():
    result = render("N-02", {"creditor_name": "X", "items_needed": ["a"], "cure_days": 30})
    assert result.template_version == "1"
    assert "version" not in result.text
    assert result.data_snapshot == {"creditor_name": "X", "items_needed": ["a"], "cure_days": 30}


def test_unknown_notice_is_refused():
    with pytest.raises(FactError):
        render("N-99", {})

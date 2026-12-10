"""Official MLA citation text stays exact and unchecked details stay plain."""

import pytest

from los.operations.citations import resolve_citation

ECFR = "https://www.govinfo.gov/content/pkg/CFR-2025-title32-vol2/pdf/CFR-2025-title32-vol2-part232.pdf"
PAGES = {"232.3": 2, "232.4": 4, "232.5": 6, "232.6": 7, "232.8": 8}
USC = "https://www.govinfo.gov/content/pkg/USCODE-2024-title10/html/USCODE-2024-title10-subtitleA-partII-chap49-sec987.htm"


@pytest.mark.parametrize("section", ["232.3", "232.4", "232.5", "232.6", "232.8"])
def test_mla_citation_official_section_and_unchecked_paragraph(section):
    text = f"32 CFR § {section}(a)(1)"
    parts = resolve_citation(text)
    assert "".join(part["text"] for part in parts) == text
    assert parts == [
        {"text": f"32 CFR § {section}", "url": f"{ECFR}#page={PAGES[section]}"},
        {"text": "(a)(1)", "url": None},
    ]


def test_mla_citation_statute_and_part():
    assert resolve_citation("10 U.S.C. § 987") == [{"text": "10 U.S.C. § 987", "url": USC}]
    assert resolve_citation("32 CFR Part 232") == [{"text": "32 CFR Part 232", "url": f"{ECFR}#page=1"}]


def test_mla_citation_does_not_invent_unknown_wrong_title_or_bare_section():
    for text in ("32 CFR 232.99", "12 CFR § 232.6", "some 232.6 words", "32 CFR 232.6.1"):
        assert resolve_citation(text) == [{"text": text, "url": None}]


def test_mla_citation_does_not_disturb_reg_b():
    assert resolve_citation("12 CFR § 1002.9(c)(1)") == [
        {"text": "12 CFR ", "url": None},
        {"text": "§ 1002.9(c)(1)", "url": "https://www.consumerfinance.gov/rules-policy/regulations/1002/9/#c-1"},
    ]


def test_mla_citation_statute_unchecked_subparagraph_is_plain():
    assert resolve_citation("10 U.S.C. § 987(e)(1)") == [
        {"text": "10 U.S.C. § 987", "url": USC},
        {"text": "(e)(1)", "url": None},
    ]


def test_mla_citation_section_sign_and_other_citations_coexist():
    value = "§ 232.6(d), 12 CFR 1026.19(f)(1)(ii)(A)"
    parts = resolve_citation(value)
    assert "".join(row["text"] for row in parts) == value
    assert parts[0] == {"text": "§ 232.6", "url": f"{ECFR}#page=7"}
    assert any(
        row["url"] == "https://www.consumerfinance.gov/rules-policy/regulations/1026/19/#f-1-ii-A" for row in parts
    )

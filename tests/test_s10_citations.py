"""Official citation targets preserve the displayed text and never invent links."""

import ast
import csv
import re
from pathlib import Path
from urllib.parse import urlparse

import pytest

from los.operations.citations import resolve_citation


@pytest.mark.parametrize(
    ("citation", "expected"),
    [
        ("§ 1002.9(c)(1)", "https://www.consumerfinance.gov/rules-policy/regulations/1002/9/#c-1"),
        ("12 CFR 1024.2(b)", "https://www.consumerfinance.gov/rules-policy/regulations/1024/2/"),
        ("12 CFR 1024.5", "https://www.consumerfinance.gov/rules-policy/regulations/1024/5/"),
        ("12 CFR part 1024", "https://www.consumerfinance.gov/rules-policy/regulations/1024/"),
        (
            "12 CFR 614.4935(b)",
            "https://www.govinfo.gov/content/pkg/CFR-2025-title12-vol7/xhtml/CFR-2025-title12-vol7.html#seqnum614.4935",
        ),
        (
            "15 U.S.C. 1681m(a)",
            "https://www.govinfo.gov/content/pkg/USCODE-2024-title15/html/USCODE-2024-title15-chap41-subchapIII-sec1681m.htm",
        ),
    ],
)
def test_official_citation_target(citation, expected):
    parts = resolve_citation(citation)
    assert "".join(part["text"] for part in parts) == citation
    assert [part["url"] for part in parts if part["url"]] == [expected]


def test_citation_keeps_unmatched_text_and_does_not_use_hostile_urls():
    text = "<script>unknown</script>; https://evil.example/steal"
    assert resolve_citation(text) == [{"text": text, "url": None}]


def test_section_range_is_two_official_sections_not_a_fabricated_anchor():
    citation = "12 CFR 614.4350 to 614.4359"
    parts = resolve_citation(citation)
    assert "".join(part["text"] for part in parts) == citation
    assert [part["url"].split("#")[-1] for part in parts if part["url"]] == ["seqnum614.4350", "seqnum614.4359"]


def test_displayed_reference_citations_have_official_sources():
    root = Path(__file__).resolve().parents[1] / "data" / "reference"
    files = [*sorted((root / "deadline_rules").glob("*.csv")), root / "notices.csv", root / "regimes.csv"]
    values = set()
    for path in files:
        with path.open(encoding="utf-8", newline="") as handle:
            values.update((row.get("cite") or row.get("citation") or "").strip() for row in csv.DictReader(handle))
    for citation in values - {""}:
        parts = resolve_citation(citation)
        assert "".join(item["text"] for item in parts) == citation
        links = [item["url"] for item in parts if item["url"]]
        assert links, citation
        assert all(
            urlparse(url).scheme == "https"
            and urlparse(url).hostname in {"www.govinfo.gov", "www.consumerfinance.gov", "ww3.fca.gov"}
            for url in links
        ), citation


def test_citation_shorthand_uses_only_verified_targets():
    parts = resolve_citation("12 CFR 1002.9(a)(2), (b); 12 CFR 617.7300")
    assert "".join(item["text"] for item in parts) == "12 CFR 1002.9(a)(2), (b); 12 CFR 617.7300"
    assert [item["url"] for item in parts if item["url"]] == [
        "https://www.consumerfinance.gov/rules-policy/regulations/1002/9/#a-2",
        "https://www.consumerfinance.gov/rules-policy/regulations/1002/9/#b",
        "https://www.govinfo.gov/content/pkg/CFR-2025-title12-vol7/xhtml/CFR-2025-title12-vol7.html#seqnum617.7300",
    ]


def test_rule_authority_literals_have_an_official_source():
    root = Path(__file__).resolve().parents[1] / "src" / "los" / "rules"
    citations = {
        node.value
        for path in root.glob("*.py")
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
        if isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and re.match(r"^(12 CFR |15 U\.S\.C\.|FCA YBS reporting guidance)", node.value)
    }
    assert citations
    for citation in citations:
        assert any(part["url"] for part in resolve_citation(citation)), citation


def test_verified_shorthand_range_and_unsupported_reference():
    parts = resolve_citation("12 CFR 1003.3(c)(9)-(10); imaginary 99 CFR 123.45")
    assert [part["url"] for part in parts if part["url"]] == [
        "https://www.consumerfinance.gov/rules-policy/regulations/1003/3/#c-9",
        "https://www.consumerfinance.gov/rules-policy/regulations/1003/3/#c-10",
    ]
    assert "imaginary 99 CFR 123.45" in "".join(part["text"] for part in parts if part["url"] is None)


@pytest.mark.parametrize(
    ("citation", "url"),
    [
        ("Reg B Appendix A", "https://www.consumerfinance.gov/rules-policy/regulations/1002/a/"),
        ("Reg C Appendix B", "https://www.consumerfinance.gov/rules-policy/regulations/1003/b/"),
        (
            "Regulation Z comment 3(a)-3",
            "https://www.consumerfinance.gov/rules-policy/regulations/1026/3/#3-a-Interp-3",
        ),
        (
            "5 U.S.C. 6103(a)",
            "https://www.govinfo.gov/content/pkg/USCODE-2024-title5/html/USCODE-2024-title5-partIII-subpartE-chap61-subchapI-sec6103.htm",
        ),
    ],
)
def test_checked_appendix_comment_and_statute(citation, url):
    assert [part["url"] for part in resolve_citation(citation) if part["url"]] == [url]


def test_fca_shorthand_section_range_keeps_both_sections():
    parts = resolve_citation("§§ 617.7100–7130")
    assert [item["url"].split("#")[-1] for item in parts if item["url"]] == ["seqnum617.7100", "seqnum617.7130"]

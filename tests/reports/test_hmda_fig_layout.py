from pathlib import Path

from los.reports.hmda_fig_layout import load_guide

REFERENCE = Path(__file__).resolve().parents[2] / "data" / "reference"


def test_published_editions_have_complete_ordered_fields():
    guides = [load_guide(REFERENCE, year) for year in (2026, 2027)]
    for year, guide in zip((2026, 2027), guides, strict=True):
        assert guide.year == year
        assert guide.version == "1.0"
        assert guide.url == f"https://ffiec.cfpb.gov/documentation/fig/{year}/overview"
        assert [field.number for field in guide.fields[1]] == list(range(1, 16))
        assert [field.number for field in guide.fields[2]] == list(range(1, 111))
    assert guides[0].fields == guides[1].fields
    assert load_guide(REFERENCE, 2028) is None


def test_person_fields_and_numeric_sentinels_remain_distinct():
    fields = load_guide(REFERENCE, 2026).fields[2]
    assert "Applicant or Borrower: 1" in fields[18].name
    assert "Co-Applicant or Co-Borrower: 1" in fields[24].name
    assert fields[61].sentinels == ("7777", "8888", "1111")
    assert fields[62].sentinels == ("7777", "8888", "9999", "1111")
    assert fields[61].exempt == "1111"
    assert "1111" not in fields[63].codes
    assert fields[72].na == "NA"
    assert fields[72].exempt == "Exempt"
    assert fields[68].missing.startswith("Blank")
    assert fields[10].na is None
    assert fields[14].name == "State"
    assert fields[18].name.endswith(": 1")
    assert fields[32].name.endswith(": 1")
    assert "NA for a purchased loan (action 6)" in fields[3].applicability
    assert "Actions 4, 5, 6" in fields[79].applicability
    assert "unknown units do not establish NA" in fields[91].applicability
    assert "even without a co-applicant" in fields[62].applicability
    assert "otherwise blank" in fields[71].applicability
    assert "open-end credit" in fields[72].applicability

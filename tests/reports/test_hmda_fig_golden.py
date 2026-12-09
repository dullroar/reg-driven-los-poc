"""Independent positional checks for fictional 2027 FIG examples.

These checks cover named structural and content conditions, not every FIG edit.
Positions are from the 2027 FIG tables 1 and 2, not the product's layout.
"""

from datetime import datetime
from pathlib import Path

import pytest

from los.reports.hmda_fig_exemption import InstitutionProof, VolumeEvidence, assess_exemption, validate_elections
from los.reports.hmda_fig_layout import load_guide
from los.reports.hmda_fig_validation import validate_fig

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "hmda"


def independent_check(text, *, partial_exemption=False):
    lines = text.splitlines()
    assert lines
    rows = [line.split("|") for line in lines]
    assert len(rows[0]) == 15 and all(len(row) == 110 for row in rows[1:])
    sheet = rows[0]
    assert sheet[0] == "1" and sheet[2:4] == ["2027", "4"]
    assert int(sheet[12]) == len(rows) - 1
    assert all(sheet)
    for row in rows[1:]:
        assert row[0] == "2" and row[1] == sheet[14]
        uli = row[2]
        assert uli.startswith(row[1]) and 23 <= len(uli) <= 45 and uli.isalnum()
        assert int("".join(str(int(c, 36)) for c in uli)) % 97 == 1
        for pos in (4, 12):
            datetime.strptime(row[pos - 1], "%Y%m%d")
        assert row[10] in {"1", "3"}
        # Applicant and co-applicant are distinct; numbered slots are not additional people.
        assert (row[18], row[24], row[32], row[40], row[50], row[51]) == ("2", "1", "5", "3", "1", "2")
        assert (row[61], row[62]) == ("740", "690")
        blanks = (
            set(range(20, 25))
            | set(range(26, 31))
            | set(range(34, 41))
            | set(range(42, 49))
            | {65, 67, 69, 70, 71, 72}
            | set(range(97, 102))
            | set(range(103, 108))
        )
        if row[10] == "1":
            blanks |= {76, 77}
        assert {i for i, value in enumerate(row, 1) if not value} == blanks
        if row[10] == "3":
            assert row[67] == "3" and row[58] == "NA"
            assert all(row[i - 1] == "NA" for i in (73, 74, 75, 76, 77, 78))
        else:
            assert row[67] == "10"
        if "Exempt" in (row[72], row[73]):
            assert partial_exemption and row[72:74] == ["Exempt", "Exempt"]
    return rows


def test_hmda_filing_golden_originated_and_denied_two_people():
    rows = independent_check((FIXTURES / "golden-2027.txt").read_text())
    assert [row[10] for row in rows[1:]] == ["1", "3"]
    other = independent_check((FIXTURES / "golden-credit-union-2027.txt").read_text(), partial_exemption=True)
    assert rows[0][14] != other[0][14]
    assert rows[1][72:74] == ["3000.00", "NA"]


def test_hmda_filing_golden_partial_exemption_requires_proof():
    text = (FIXTURES / "golden-credit-union-2027.txt").read_text()
    with pytest.raises(AssertionError):
        independent_check(text)
    proof = InstitutionProof(
        text.splitlines()[0].split("|")[14],
        "fictional-insurance",
        "fictional-reportability",
        "closed_end",
        (
            VolumeEvidence(2025, "closed_end", 100, "fictional-2025-count"),
            VolumeEvidence(2026, "closed_end", 200, "fictional-2026-count"),
        ),
        "fictional-no-merger",
    )
    assessment = assess_exemption(proof, reporting_year=2027, transaction_class="closed_end")
    assert assessment.eligible and not validate_elections({73: "Exempt", 74: "Exempt"}, assessment)
    rows = independent_check(text, partial_exemption=assessment.eligible)
    assert rows[0][11] == "5" and rows[1][72:74] == ["Exempt", "Exempt"]


@pytest.mark.parametrize("mutation", ["swap", "column", "uli", "action", "date", "blank", "count"])
def test_hmda_filing_golden_rejects_mutations(mutation):
    lines = (FIXTURES / "golden-2027.txt").read_text().splitlines()
    row = lines[2].split("|")
    if mutation == "count":
        sheet = lines[0].split("|")
        sheet[12] = "9"
        lines[0] = "|".join(sheet)
    elif mutation == "swap":
        row[18], row[24] = row[24], row[18]
    elif mutation == "column":
        row.pop()
    elif mutation == "uli":
        row[2] = row[2][:-1] + ("0" if row[2][-1] != "0" else "1")
    elif mutation == "action":
        row[10] = "9"
    elif mutation == "date":
        row[11] = "20270231"
    else:
        row[71] = "unexpected"
    lines[2] = "|".join(row)
    with pytest.raises((AssertionError, ValueError)):
        independent_check("\n".join(lines))


def test_hmda_filing_product_validator_compared_separately():
    reference = Path(__file__).resolve().parents[2] / "data" / "reference"
    guide = load_guide(reference, 2027)
    bank = (FIXTURES / "golden-2027.txt").read_text()
    credit_union = (FIXTURES / "golden-credit-union-2027.txt").read_text()
    bank_result = validate_fig(bank, guide, reference_dir=reference)
    assert not bank_result["findings"]
    unsupported = validate_fig(credit_union, guide, reference_dir=reference)
    assert any(set(item["fields"]) & {73, 74} for item in unsupported["findings"])
    supported = validate_fig(credit_union, guide, reference_dir=reference, exempt_fields_by_line={2: {73, 74}})
    assert not supported["findings"]
    assert supported["not_run"]  # Only the named implemented edits were checked.

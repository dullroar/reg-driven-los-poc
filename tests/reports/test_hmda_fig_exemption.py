"""A partial exemption needs separate simulated institution evidence."""

from dataclasses import replace

import pytest

from los.reports.hmda_fig_exemption import InstitutionProof, VolumeEvidence, assess_exemption, validate_elections


def proof():
    return InstitutionProof(
        institution_id="synthetic-credit-union",
        insured_credit_union_evidence_id="synthetic-insurance",
        hmda_reportability_evidence_id="synthetic-reportability",
        transaction_class="closed_end",
        volume_records=(
            VolumeEvidence(2025, "closed_end", 100, "synthetic-2025"),
            VolumeEvidence(2026, "closed_end", 499, "synthetic-2026"),
        ),
        no_merger_evidence_id="synthetic-no-merger",
    )


def assess(value, year=2027, kind="closed_end"):
    return assess_exemption(value, reporting_year=year, transaction_class=kind)


def test_hmda_fig_exemption_paired_election():
    result = assess(proof())
    assert result.eligible and result.eligible_positions == {73, 74}
    assert not validate_elections({73: "Exempt", 74: "Exempt"}, result)
    assert validate_elections({73: "NA", 74: "Exempt"}, result)
    assert validate_elections({62: "Exempt", 68: "1111"}, result)
    assert validate_elections({73: "Exempt", 74: "Exempt"}, assess(None))
    assert not validate_elections({12: "1111", 95: "1111"}, result)
    assert "not modeled" in validate_elections({68: "1111"}, result)[0]
    assert "not modeled" in validate_elections({75: "Exempt"}, result)[0]


@pytest.mark.parametrize("count", [24, 500, -1, 1.5, True, None])
def test_hmda_fig_exemption_counts_fail_closed(count):
    base = proof()
    record = replace(base.volume_records[0], originated=count)
    assert not assess(replace(base, volume_records=(record, base.volume_records[1]))).eligible


def test_hmda_fig_exemption_year_class_and_evidence():
    base = proof()
    assert not assess(base, year=2028).eligible
    assert not assess(base, kind="open_end").eligible
    assert not assess(replace(base, no_merger_evidence_id="")).eligible
    assert not assess(replace(base, insured_credit_union_evidence_id="")).eligible
    assert not assess(replace(base, hmda_reportability_evidence_id="")).eligible
    assert not assess({"insured": True, "eligible": True}).eligible
    assert not assess(replace(base, volume_records=(base.volume_records[0], base.volume_records[0]))).eligible

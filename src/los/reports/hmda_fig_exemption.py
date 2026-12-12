"""Fictional, evidence-scoped HMDA partial exemption assessment.

This isolated helper models an insured credit union only. Evidence IDs identify
the fixture's simulated source records; they do not authenticate real records.
See 12 CFR 1003.3(c)(11), (d)(1)-(4), and the 2026/2027 FFIEC FIG.
"""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class VolumeEvidence:
    year: int
    transaction_class: str
    originated: int
    evidence_id: str


@dataclass(frozen=True)
class InstitutionProof:
    institution_id: str
    insured_credit_union_evidence_id: str
    hmda_reportability_evidence_id: str
    transaction_class: str
    volume_records: tuple[VolumeEvidence, ...]
    no_merger_evidence_id: str


# The modeled election covers only the paired loan-cost fields.
ELIGIBLE_POSITIONS = frozenset({73, 74})
NUMERIC_POSITIONS = frozenset({62, 63, 64, 66, 68, 84, 85, 86, 87, 89, 90, 93, 94, 96, 102, 108, 109, 110})


@dataclass(frozen=True)
class ExemptionAssessment:
    eligible: bool
    reason: str
    eligible_positions: frozenset[int] = frozenset()


def assess_exemption(profile: Any, *, reporting_year: int, transaction_class: str) -> ExemptionAssessment:
    """Assess simulated credit-union proof; malformed and unsupported inputs fail closed."""

    def fail(reason: str) -> ExemptionAssessment:
        return ExemptionAssessment(False, reason)

    if not isinstance(profile, InstitutionProof):
        return fail("A typed institution evidence record is required.")
    ids = (
        profile.institution_id,
        profile.insured_credit_union_evidence_id,
        profile.hmda_reportability_evidence_id,
        profile.no_merger_evidence_id,
    )
    if not all(isinstance(value, str) and value.strip() for value in ids):
        return fail("Institution, insurance, HMDA scope and no-merger evidence IDs are required.")
    if type(reporting_year) is not int or reporting_year < 2:
        return fail("The reporting year is invalid.")
    if transaction_class != "closed_end" or profile.transaction_class != transaction_class:
        return fail("Only the evidenced closed-end class is modeled.")
    if not isinstance(profile.volume_records, tuple) or len(profile.volume_records) != 2:
        return fail("Two annual closed-end origination records are required.")
    years = set()
    for record in profile.volume_records:
        if not isinstance(record, VolumeEvidence) or type(record.year) is not int or type(record.originated) is not int:
            return fail("Annual origination evidence must have integer year and count.")
        if (
            record.transaction_class != transaction_class
            or not isinstance(record.evidence_id, str)
            or not record.evidence_id.strip()
        ):
            return fail("Each annual count needs matching class and evidence ID.")
        if not 25 <= record.originated < 500:
            return fail("This fixture models 25 to 499 countable closed-end originations in each year.")
        years.add(record.year)
    if years != {reporting_year - 1, reporting_year - 2}:
        return fail("Annual counts must cover the two preceding calendar years.")
    return ExemptionAssessment(
        True, "Simulated insured credit union proof meets the modeled conditions.", ELIGIBLE_POSITIONS
    )


def validate_elections(cells: dict[int, str], assessment: ExemptionAssessment) -> list[str]:
    """Reject unsupported markers and a split section 1003.4(a)(17) election."""
    errors = []
    for number, value in cells.items():
        if value != "Exempt" and not (value == "1111" and number in NUMERIC_POSITIONS):
            continue
        if number not in ELIGIBLE_POSITIONS:
            errors.append(f"Field {number}: this exemption election is not modeled.")
        elif not assessment.eligible or number not in assessment.eligible_positions or value != "Exempt":
            errors.append(f"Field {number}: exemption is not supported by the institution evidence.")
    if (cells.get(73) == "Exempt") != (cells.get(74) == "Exempt"):
        errors.append("Fields 73 and 74 must use the same exemption election.")
    return errors

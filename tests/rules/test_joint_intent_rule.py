"""Joint intent depends on the real application date and the exact applicants."""

from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

from los.rules.ar_joint_intent import assess_joint_intent
from los.rules.base import RuleContext


def joint_context(evidence, *, received=None, second_role="co_applicant"):
    return RuleContext.for_test(
        as_of=date(2027, 3, 1),
        facts={
            ("application", "A"): {
                "received_at": received or datetime(2027, 1, 5, 10, tzinfo=ZoneInfo("America/Chicago")),
                "joint_intent_evidence": evidence,
            },
            ("application_party", "L1"): {"role": "applicant"},
            ("application_party", "L2"): {"role": second_role},
        },
        children={("application", "A", "application_party"): ["L1", "L2"]},
        parents={("application_party", "L1", "party"): "P1", ("application_party", "L2", "party"): "P2"},
    )


def joint_evidence(**changes):
    return {
        "method": "signed_joint_application_form",
        "date": "2027-01-05",
        "applicant_party_ids": ["P1", "P2"],
        "reference": "DOC-1",
        **changes,
    }


def test_joint_intent_same_date_and_late_policy_candidate():
    ctx = joint_context(joint_evidence())
    assert assess_joint_intent(ctx, "A").outcome == "joint_intent_proved"
    assert "application:A:joint_intent_evidence" in ctx.facts_read
    assert assess_joint_intent(joint_context(joint_evidence(date="2027-01-06")), "A").outcome == "late_joint_intent"


@pytest.mark.parametrize(
    "evidence",
    [
        joint_evidence(date="2027-03-02"),
        joint_evidence(date="2027-01-04"),
        joint_evidence(applicant_party_ids=["P1", "OTHER"]),
        joint_evidence(method="note_signatures"),
        joint_evidence(reference=""),
    ],
)
def test_joint_intent_invalid_proof_never_gets_late_exception(evidence):
    assert assess_joint_intent(joint_context(evidence), "A").outcome == "indeterminate"


def test_joint_intent_one_applicant_and_unknown_roster():
    assert assess_joint_intent(joint_context(None, second_role="guarantor"), "A").outcome == "not_joint"
    assert assess_joint_intent(joint_context(joint_evidence(), second_role="Unknown"), "A").outcome == "indeterminate"
    assert (
        assess_joint_intent(joint_context(joint_evidence(), second_role="unrecognized_role"), "A").outcome
        == "indeterminate"
    )


@pytest.mark.parametrize(
    "method",
    [
        "signed_joint_application_form",
        "initialed_joint_application_form",
        "recorded_joint_intent_affirmation",
        "electronic_joint_intent_affirmation",
    ],
)
def test_joint_intent_specific_affirmations_have_legal_citation(method):
    result = assess_joint_intent(joint_context(joint_evidence(method=method)), "A")
    assert result.outcome == "joint_intent_proved" and result.cites == ("12 CFR 1002.7(d)(1)",)


@pytest.mark.parametrize("day", ["20270105", "2027-W01-2", "2027-1-5"])
def test_joint_intent_requires_iso_calendar_date(day):
    assert assess_joint_intent(joint_context(joint_evidence(date=day)), "A").outcome == "indeterminate"

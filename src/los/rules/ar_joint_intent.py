"""Record-level joint-intent assessment for the G-03 offer condition.

The policy exception is an override outcome, never a finding of legal proof.
"""

from datetime import date, datetime
from functools import partial
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.rules.base import INDETERMINATE, MissingFact, Result, RuleContext, rule
from los.spec import implements

OUTCOMES = ("not_joint", "joint_intent_proved", "late_joint_intent", INDETERMINATE, "late_demo_exception")
APPLICANTS = frozenset({"applicant", "borrower", "co_applicant", "co_borrower"})
PARTY_ROLES = APPLICANTS | frozenset(
    {
        "guarantor",
        "collateral_owner",
        "authorized_signer",
        "beneficial_owner",
        "seller",
        "settlement_agent",
        "evaluator",
        "territory_notice_institution",
    }
)
METHODS = frozenset(
    {
        "signed_joint_application_form",
        "initialed_joint_application_form",
        "recorded_joint_intent_affirmation",
        "electronic_joint_intent_affirmation",
    }
)
CITES = ("12 CFR 1002.7(d)(1)",)


@rule("G-03", subject="application", outcomes=OUTCOMES)
@implements("G-03", "055")
def assess_joint_intent(ctx: RuleContext, application_id: str) -> Result:
    """Assess each applicant's recorded affirmation against the application date."""
    result = partial(Result, cites=CITES)
    people: set[str] = set()
    links: list[dict[str, str]] = []
    missing: list[str] = []
    for link_id in sorted(ctx.children("application", application_id, "application_party")):
        try:
            role = ctx.fact("application_party", link_id, "role")
            person = ctx.parent("application_party", link_id, "party")
        except MissingFact as error:
            missing.append(error.reference)
            continue
        roles = (
            {role}
            if isinstance(role, str)
            else set(role)
            if isinstance(role, list) and all(isinstance(r, str) for r in role)
            else set()
        )
        if not roles or not roles <= PARTY_ROLES:
            missing.append(f"application_party:{link_id}:role")
            continue
        links.append({"link_id": link_id, "party_id": person, "role": ",".join(sorted(roles))})
        if roles & APPLICANTS:
            people.add(person)
    details = {"applicant_party_ids": sorted(people), "role_links": links}
    if missing or not people:
        return result(
            INDETERMINATE,
            details=details,
            rationale="The applicant roster is not established.",
            missing_facts=tuple(missing or [f"application:{application_id}:applicants"]),
        )
    if len(people) == 1:
        return result("not_joint", details=details, rationale="The application has one applicant.")
    try:
        received = ctx.fact("application", application_id, "received_at")
        evidence = ctx.fact("application", application_id, "joint_intent_evidence")
    except MissingFact as error:
        return result(
            INDETERMINATE,
            details=details,
            rationale="Joint intent evidence or the application date is missing.",
            missing_facts=(error.reference,),
        )
    if not isinstance(received, datetime) or received.tzinfo is None or received.utcoffset() is None:
        return result(INDETERMINATE, details=details, rationale="The application date is not established.")
    app_date = received.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
    details["application_date"] = app_date.isoformat()
    if not isinstance(evidence, dict):
        return result(
            INDETERMINATE, details=details, rationale="The joint intent record is not a documented affirmation."
        )
    parties = evidence.get("applicant_party_ids")
    if (
        not isinstance(evidence.get("method"), str)
        or evidence.get("method") not in METHODS
        or not isinstance(evidence.get("reference"), str)
        or not evidence["reference"].strip()
        or not isinstance(parties, list)
        or any(not isinstance(p, str) or not p for p in parties)
        or len(set(parties)) != len(parties)
        or set(parties) != people
    ):
        return result(
            INDETERMINATE,
            details=details,
            rationale="The joint intent record does not identify each applicant's affirmation.",
        )
    try:
        date_text = evidence["date"]
        intent_date = date.fromisoformat(date_text)
        if date_text != intent_date.isoformat():
            raise ValueError("expected YYYY-MM-DD")
    except (KeyError, TypeError, ValueError):
        return result(INDETERMINATE, details=details, rationale="The joint intent date is not established.")
    details["intent_date"] = intent_date.isoformat()
    if intent_date > ctx.as_of or intent_date < app_date:
        return result(
            INDETERMINATE,
            details=details,
            rationale="The joint intent date is inconsistent with the application or current date.",
        )
    if intent_date > app_date:
        return result(
            "late_joint_intent",
            details=details,
            rationale="The applicants stated joint intent after the application date.",
        )
    return result(
        "joint_intent_proved", details=details, rationale="Each applicant stated joint intent at application."
    )

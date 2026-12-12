"""Conservative next steps grounded in an existing authorized operation.

No mapping means that no specific corrective act has been established.
"""

from los.operations.registry import Call, operation

_ADVICE = {
    **{
        code: {
            "text": "Ask a Loan Officer to review the Loan Estimate and the consumer's intent evidence.",
            "role": "loan_officer",
            "operation": "events.list",
        }
        for code in ("G01_NO_LOAN_ESTIMATE_RECEIPT", "G01_NO_INTENT_TO_PROCEED")
    },
    "G02_NO_LOAN_ESTIMATE": {
        "text": "Ask a Loan Officer to review the Loan Estimate delivery evidence.",
        "role": "loan_officer",
        "operation": "events.list",
    },
    **{
        code: {
            "text": "Ask a Compliance Specialist to review the register quarter and its evidence.",
            "role": "compliance",
            "operation": "hmda.quarter",
        }
        for code in (
            "G08_REVIEW",
            "G08_QUARTER_INVALID",
            "G08_ALREADY_LOCKED",
            "G08_ROW_MISSING",
            "G08_ROW_NOT_VALID",
            "G08_ROW_STALE",
            "G08_LINEAGE_MISSING",
            "G08_ACTION_STATE_CONFLICT",
            "G08_ACTION_UNVERIFIED",
        )
    },
    **{
        f"{gate}_MLA_{kind}_REVIEW": {
            "text": "Ask a Loan Officer to review the military lending evidence for this credit request.",
            "role": "loan_officer",
            "operation": "mla_draft.assess",
        }
        for gate in ("G03", "G05")
        for kind in ("COVERAGE", "CONSUMER")
    },
    **{
        f"{gate}_MLA_MAPR_REVIEW": {
            "text": "Ask a Loan Officer to review the military lending rate assessment for this credit request.",
            "role": "loan_officer",
            "operation": "mla_draft.mapr_assessment",
        }
        for gate in ("G03", "G05")
    },
    "G03_ORGANIZATION_MISSING": {
        "text": "Ask a Loan Officer to record the originating institution and office.",
        "role": "loan_officer",
        "operation": "organizations.assign",
    },
    **{
        code: {
            "text": "Ask the Closer to review the approved and executed terms and their supporting documents.",
            "role": "closer",
            "operation": "closing.get",
        }
        for code in ("G05_TERMS_MISSING", "G05_TERMS_DIFFER")
    },
    "G03_VALUATION_MISSING": {
        "text": "Ask a Credit Analyst to review the valuation that the decision will rely on.",
        "role": "underwriter",
        "operation": "gates.check",
    },
    **{
        code: {
            "text": "Ask a Loan Officer to review the valuation copy and its delivery evidence.",
            "role": "loan_officer",
            "operation": "gates.check",
        }
        for code in ("DL-14_NOT_MET", "DL-16_NOT_MET")
    },
}


def advice(code: str) -> dict[str, str] | None:
    item = _ADVICE.get(code)
    return (
        dict(item)
        if item is not None
        else {
            "text": "Ask a Compliance Specialist to review this gate.",
            "role": "compliance",
            "operation": "gates.check",
        }
    )


@operation(
    "gates.stop_advice",
    "GET",
    "/gates/stop-advice",
    summary="Read suggested review steps for gate blockers",
    roles=(
        "loan_officer",
        "customer_service_rep",
        "underwriter",
        "approver",
        "closer",
        "funding_authorizer",
        "funding_releaser",
        "compliance",
        "examiner",
        "administrator",
    ),
)
def stop_advice(call: Call) -> dict:
    """Read a suggested role and operation for a blocker code; this does not authorize or perform an act."""
    return {"next_step": advice(str(call.query.get("code", "")))}

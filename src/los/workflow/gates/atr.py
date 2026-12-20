"""Apply the recorded ability-to-repay review to the terms of the gated act."""

from los.services import atr
from los.workflow.decision import normalize_proposed_terms
from los.workflow.gates import Blocker
from los.workflow.terms import current_terms


def blockers(rt, application, gate_id, *, proposed_terms=None, at=None, decision=None):
    """Return one ATR blocker for each covered or unresolved request."""
    closing = gate_id == "G-05"
    prefix = "G05" if closing else "G03"
    results = []
    for row in rt.conn.execute("SELECT id FROM credit_request WHERE application_id=? ORDER BY rowid", (application,)):
        request = row["id"]
        result, fact = atr.assessment(rt, request, at=at)
        if result.details.get("scope") == "not_applicable":
            continue
        if result.details.get("scope") != "covered":
            code = "ATR_SCOPE_UNRESOLVED"
            reason = "Document whether the ability-to-repay rule applies"
        elif fact is None:
            code = "ATR_EVIDENCE_INCOMPLETE"
            reason = "Verify the ability-to-repay factors and record the Credit Analyst’s conclusion"
        elif fact.value.get("conclusion") != "can_repay":
            code = "ATR_CONCLUSION_UNSUPPORTED"
            reason = "The Credit Analyst’s conclusion shows an ability-to-repay concern"
        else:
            if closing:
                proposed = normalize_proposed_terms({request: current_terms(rt, request, "executed")})
            else:
                proposed = normalize_proposed_terms(proposed_terms)
                if decision is None and proposed_terms is None:
                    continue
            if proposed and proposed.get(request) == fact.value.get("terms"):
                continue
            code = "ATR_TERMS_REVIEW"
            reason = (
                "Review ability to repay for the executed loan terms"
                if closing
                else ("Review ability to repay for the proposed loan terms")
            )
        results.append(Blocker(f"{prefix}_{code}", f"{reason} for '{request}'.", "AR-22"))
    return results

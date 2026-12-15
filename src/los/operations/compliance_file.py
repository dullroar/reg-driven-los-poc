"""The compliance file of one application: the proof of each regime (step e03 of plan role-pilot).

An operation here reads the call and calls one report function. It holds no rule.
"""

from __future__ import annotations

from los.operations.citations import resolve_citation
from los.operations.registry import Call, NotFound, operation
from los.reports import compliance_file


@operation(
    "compliance_file.get",
    "GET",
    "/applications/{application_id}/compliance-file",
    summary="Show the compliance file of an application: each regime with its proof",
)
def get_compliance_file(call: Call) -> dict:
    """Result: `{"head", "regimes", "other_notices", "decision", "people", "monitoring_information"}`.

    `head`: `{"application_id", "application_number", "status", "assigned_officer", "audit",
    "parties": [{"party_id", "name", "roles"}],
    "credit_requests": [{"credit_request_id", "product_id", the four amounts, "purposes"}], "main_events":
    [{"event_type", "label", "occurred_at"}]}`. A user is `{"user_id", "display_name"}`.
    `audit` lists exact-source rate-spread and scoped consummation comparisons, missing evidence,
    checks not run, and citation review. Review each conflict to determine its cause.
    An unresolved citation needs review; it can still be valid.

    `regimes`, one item for each regime of `regimes.csv`: `{"regime_id", "label", "regulator", "citation", "mark",
    "reasons", "determinations", "overrides", "deadlines" (legal deadlines only, with `met_by`), "notices" (sent
    notices)}`. `other_notices` holds the sent notices of no regime.
    `suite_directory` adds current local evidence for the 18 domains and the separate auditor.
    A military lending deadline can include `mla_scope` with `credit_request_id`, `recipient_party_id`,
    `recipient` and the matching `satisfaction_event_id` or null.

    `decision`: `{"items": [each credit decision with `basis`, `decided_by`, `delegation`, `reasons`, `exceptions` and
    `credit_narrative` or null], "exceptions_on_file", "compensating_controls"}`.

    `people`: the users who `entered_financial_facts`, `ordered_valuation`, `decided`, `authorized_funds` and
    `released_funds`.

    `monitoring_information`: `{"required", "requested_at", "recorded", "recorded_parties", "access_log_count",
    "refused_count"}`. It never holds a value of the monitoring information (MI-2). The operation changes nothing.
    404 for an unknown application."""
    application_id = call.path["application_id"]
    found = call.rt.conn.execute("SELECT 1 FROM application WHERE id = ?", (application_id,)).fetchone()  # read model
    if found is None:
        raise NotFound(f"there is no application {application_id}")
    result = compliance_file.compliance_file(call.rt, application_id, include_suite_directory=True)
    unresolved, duplicates = [], []
    for regime in result["regimes"]:
        for item in regime["determinations"]:
            seen = set()
            for citation in item["citations"]:
                if not isinstance(citation, str) or not citation.strip():
                    continue
                ref = {
                    "rule_id": item["rule_id"],
                    "determination_id": item["determination_id"],
                    "subject_ref": item["subject_ref"],
                    "citation": citation,
                }
                if citation in seen:
                    duplicates.append(ref)
                else:
                    seen.add(citation)
                    if not any(part["url"] for part in resolve_citation(citation)):
                        unresolved.append(ref)
    result["head"]["audit"]["citation_review"] = {"unresolved": unresolved, "duplicates": duplicates}
    return result

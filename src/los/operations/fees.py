"""Fee operations: charge a fee that gate G-01 allows (requirement 058)."""

from __future__ import annotations

from los.operations.registry import Call, GateBlocked, NotFound, operation
from los.workflow.fees import impose_fee
from los.workflow.gates import check


@operation(
    "fees.charge",
    "POST",
    "/applications/{application_id}/fees",
    summary="Charge a fee on a credit request",
    roles=("loan_officer",),
    body={
        "credit_request_id": "Id",
        "fee_type": "Code",
        "amount": "Money",
        "payee_party_id": "Id?",
        "respa_fee_proposal": "Object?",
        "fee_evidence": "Object?",
    },
)
def charge_fee(call: Call) -> dict:
    """Result: `{"ok": true, "fee_id", "application_id", "credit_request_id"}`. Gate G-01 runs first. 409
    `gate_blocked` with `blockers` (`code`, `text`, `spec_id`) when it stops the fee, for example an appraisal fee
    before the Loan Estimate is received. 404 for an unknown application. 422 `invalid_fact` for an unknown fee
    type or an amount that is not money. An optional `respa_fee_proposal` describes the statement, charge
    purpose, loan scope, imposing institution and payer with a source document. This is not inferred from
    the fee type. An explicitly prohibited preparation charge or an unresolved documented proposal is
    refused before a fee is created. `fee_evidence` records `kind`, `bona_fide`, `best_information` and
    `estimate_basis`. For a service it also records `service`, `required`, `may_shop`, `payee` and, when
    known, `provider_name` and `selected_by_consumer`. `no_list_evidence` may describe proof that no
    list was given. The system derives the section and tolerance; a caller cannot supply the class.
    An omitted evidence object keeps the legacy fee record without a classification."""
    application_id = call.path["application_id"]
    if call.rt.conn.execute("SELECT 1 FROM application WHERE id = ?", (application_id,)).fetchone() is None:
        raise NotFound(f"there is no application {application_id}")  # read model
    body = call.body
    result = check(
        call.rt, "G-01", application_id, credit_request_id=body["credit_request_id"], fee_type=body["fee_type"]
    )
    if not result.passed:
        raise GateBlocked(result)
    fee_id = impose_fee(
        call.rt,
        body["credit_request_id"],
        body["fee_type"],
        body["amount"],
        by=call.user["user_id"],
        payee_party_id=body.get("payee_party_id"),
        respa_fee_proposal=body.get("respa_fee_proposal"),
        application_id=application_id,
        fee_evidence=body.get("fee_evidence"),
    )
    return {
        "ok": True,
        "fee_id": fee_id,
        "application_id": application_id,
        "credit_request_id": body["credit_request_id"],
    }

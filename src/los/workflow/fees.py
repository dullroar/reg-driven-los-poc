"""Imposing a fee (requirement 058).

`impose_fee` is the one way to create a `fee` entity. It checks gate G-01 first. A fee that the gate blocks is not
written.
"""

from __future__ import annotations

from los.db.connection import transaction
from los.errors import ControlError, FactError
from los.runtime import Runtime
from los.spec import implements
from los.types import money, new_id
from los.workflow.events import record_event, register_event_type
from los.workflow.gates import check

FEE_SOURCE = "staff_observed"
register_event_type("respa_fee_assessed", "Staff documented a proposed fee purpose and scope.")


@implements("058")
def impose_fee(
    rt: Runtime,
    credit_request_id: str,
    fee_type: str,
    amount: object,
    *,
    by: str,
    payee_party_id: str | None = None,
    respa_fee_proposal: dict | None = None,
    application_id: str | None = None,
) -> str:
    """Check G-01, then create the `fee` entity with `imposed_at`. Return the `fee_id`.

    Raise `ControlError` with the blockers in the message when the gate blocks. Raise `FactError` for an unknown
    credit request, an unknown fee type or an amount that is not money.
    """
    if not by:
        raise FactError("Say who imposed the fee (by).")
    request = rt.conn.execute("SELECT application_id FROM credit_request WHERE id = ?", (credit_request_id,)).fetchone()
    if request is None:
        raise FactError(f"The credit request '{credit_request_id}' does not exist.")
    if not rt.catalog.has_code("fee.fee_type", fee_type):
        raise FactError(f"'{fee_type}' is not a code of the code set fee.fee_type.")
    value = money(amount)
    result = check(rt, "G-01", request["application_id"], credit_request_id=credit_request_id, fee_type=fee_type)
    if not result.passed:
        raise ControlError(
            "The fee gate G-01 blocks: " + "; ".join(f"{b.text} [{b.code}]" for b in result.blockers),
            spec_ids=("G-01", "058"),
        )
    if application_id is not None and application_id != request["application_id"]:
        raise FactError("The credit request does not belong to this application.")
    from los.workflow.respa_fee_guard import check_proposal

    with transaction(rt.conn):
        check_proposal(rt, request["application_id"], credit_request_id, respa_fee_proposal)
        fee_id = new_id()
        now = rt.clock.now()
        rt.conn.execute(
            "INSERT INTO fee (id, credit_request_id, created_at, created_by) VALUES (?, ?, ?, ?)",
            (fee_id, credit_request_id, now.isoformat(), by),
        )

        def put(attribute: str, content: object) -> None:
            rt.store.set("fee", fee_id, attribute, content, source=FEE_SOURCE, collected_by=by)

        put("fee_type", fee_type)
        put("amount", value)
        put("imposed_at", now)
        if payee_party_id:
            put("payee_party_id", payee_party_id)
        if respa_fee_proposal is not None:
            record_event(
                rt,
                request["application_id"],
                "respa_fee_assessed",
                by=by,
                payload={"credit_request_id": credit_request_id, "fee_id": fee_id, **respa_fee_proposal},
                evidence=[respa_fee_proposal["document_id"]],
            )
        return fee_id

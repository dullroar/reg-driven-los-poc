"""Imposing a fee (requirement 058).

`impose_fee` is the one way to create a `fee` entity. It checks gate G-01 first. A fee that the gate blocks is not
written.
"""

from __future__ import annotations

from los.db.connection import transaction
from los.db.loader import after_seed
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
    fee_evidence: dict | None = None,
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
    if fee_evidence is not None:
        validate_fee_evidence(fee_evidence)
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
        put("paid_by", "applicant")
        put("imposed_at", now)
        if fee_evidence is not None:
            from los.workflow.events import events_of

            facts = dict(fee_evidence)
            if facts["kind"] == "service":
                provider = facts.get("provider_name")
                lists = [
                    e
                    for e in events_of(rt, request["application_id"], "settlement_provider_list_sent")
                    if e.payload.get("providers")
                    and e.payload.get("credit_request_id") == credit_request_id
                    and any(
                        p.get("service", "").strip().casefold() == facts["service"].strip().casefold()
                        for p in e.payload["providers"]
                    )
                    and (e.payload.get("act") == "delivered" or e.payload.get("received_on"))
                ]
                latest = max(lists, key=lambda e: (e.occurred_at, e.event_id), default=None)
                facts["list_delivered"] = True if latest else False if facts.get("no_list_evidence") else None
                facts["selected_off_list"] = bool(
                    latest
                    and provider
                    and not any(
                        p.get("name", "").strip().casefold() == provider.strip().casefold()
                        and p.get("service", "").strip().casefold() == facts["service"].strip().casefold()
                        for p in latest.payload["providers"]
                    )
                )
                put("consumer_may_shop", facts["may_shop"])
                if facts["payee"] in {"creditor", "affiliate", "third_party"}:
                    put("paid_to_category", facts["payee"])
                if provider and latest:
                    put("on_provider_list", not facts["selected_off_list"])
                facts["provider_list_event_id"] = latest.event_id if latest else None
            section, bucket = classify_fee(facts)
            put("disclosure_section", section)
            rt.store.set("fee", fee_id, "tolerance_bucket", bucket, source="system_derived", collected_by=by)
            put("tolerance_evidence", facts)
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
        from los.services import pricing

        if pricing.has_dated_apr_schedule(rt, credit_request_id):
            pricing.derive_fee_flags(rt, fee_id, by=by)
            pricing.check_dated_fee_inventory(rt, credit_request_id)
        return fee_id


@implements("057", "077")
def classify_fee(facts: dict) -> tuple[str, str]:
    """Derive the disclosure section and tolerance from documented fee facts."""
    kind = facts.get("kind")
    sections = {
        "origination": "f1",
        "recording": "g1",
        "transfer_tax": "g1",
        "prepaid_interest": "g2",
        "property_insurance": "g2",
        "property_tax": "g2",
        "escrow": "g3",
        "other": "g4",
    }
    if kind == "service":
        section = "g4" if facts.get("required") is False else "f3" if facts.get("may_shop") is True else "f2"
    elif kind in sections:
        section = sections[kind]
    else:
        raise FactError("Select a documented fee kind.")
    good = facts.get("bona_fide") is True and facts.get("best_information") is True
    exception = kind in {"prepaid_interest", "property_insurance", "property_tax", "escrow"}
    exception |= kind == "service" and facts.get("required") is False and facts.get("payee") == "third_party"
    if good and exception:
        return section, "no_limit"
    if kind == "recording":
        return section, "ten_percent_aggregate"
    if kind == "service" and facts.get("payee") == "third_party" and facts.get("may_shop") is True:
        if (
            facts.get("list_delivered") is True
            and facts.get("selected_off_list") is True
            and facts.get("selected_by_consumer") is True
        ):
            return section, "no_limit" if good else "zero"
        return section, "ten_percent_aggregate" if facts.get("list_delivered") is not None else "zero"
    return section, "zero"


def validate_fee_evidence(facts: object) -> None:
    """Reject a supplied class and incomplete facts before creating a fee."""
    allowed = {
        "kind",
        "required",
        "may_shop",
        "payee",
        "provider_name",
        "selected_by_consumer",
        "service",
        "bona_fide",
        "best_information",
        "estimate_basis",
        "no_list_evidence",
    }
    kinds = {
        "origination",
        "recording",
        "transfer_tax",
        "prepaid_interest",
        "property_insurance",
        "property_tax",
        "escrow",
        "other",
        "service",
    }
    if not isinstance(facts, dict) or set(facts) - allowed or facts.get("kind") not in kinds:
        raise FactError("Supply the fee facts, not a tolerance class.")
    for key in ("bona_fide", "best_information"):
        if type(facts.get(key)) is not bool:
            raise FactError(f"Record whether {key} applies.")
    if not isinstance(facts.get("estimate_basis"), str) or not facts["estimate_basis"].strip():
        raise FactError("Record the basis of the estimate.")
    if "no_list_evidence" in facts and (
        not isinstance(facts["no_list_evidence"], str) or not facts["no_list_evidence"].strip()
    ):
        raise FactError("Describe the evidence that no list was provided.")
    if facts["kind"] == "service":
        if not isinstance(facts.get("service"), str) or not facts["service"].strip():
            raise FactError("Record the service.")
        if type(facts.get("required")) is not bool or type(facts.get("may_shop")) is not bool:
            raise FactError("Record required service and shopping permission.")
        if facts.get("payee") not in {"creditor", "affiliate", "third_party", "broker"}:
            raise FactError("Record the payee relationship.")
        if facts.get("selected_by_consumer") is not None and type(facts["selected_by_consumer"]) is not bool:
            raise FactError("Record who selected the provider.")
        if facts.get("provider_name") is not None and (
            not isinstance(facts["provider_name"], str) or not facts["provider_name"].strip()
        ):
            raise FactError("Supply a provider name or leave it empty.")


@after_seed
def derive_seed_fees(conn, store) -> None:
    """Derive the disclosure fields for synthetic fees with documented facts."""
    for row in conn.execute("SELECT id FROM fee"):
        evidence = store.get("fee", row["id"], "tolerance_evidence")
        if evidence is None:
            continue
        validate_fee_evidence(evidence.value)
        section, bucket = classify_fee(evidence.value)
        store.set("fee", row["id"], "disclosure_section", section, source="seed", collected_by="seed")
        store.set("fee", row["id"], "tolerance_bucket", bucket, source="system_derived", collected_by="seed")

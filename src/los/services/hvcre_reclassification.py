"""Record an authorized HVCRE reclassification for a booked facility."""

import json
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from los.db.connection import transaction
from los.errors import FactError
from los.rules import determinations
from los.rules.ar19_hvcre import has_observed_cash_flow
from los.rules.engine import run_rules
from los.services.facts import create_row
from los.spec import implements
from los.workflow.events import record_event


def _document_versions(rt, document_id):
    if not isinstance(document_id, str):
        raise FactError("Select a recorded evidence document.")
    facts = rt.store.current("document", document_id)
    source = facts.get("source")
    received = facts.get("received_or_generated_at")
    if (
        not source
        or not isinstance(source.value, str)
        or not source.value.strip()
        or not received
        or not isinstance(received.value, datetime)
        or received.value.tzinfo is None
        or received.value > rt.clock.now()
        or "document_type" not in facts
    ):
        raise FactError("Select a dated evidence document with a named source.")
    # Bind the exact immutable metadata versions. This is not verification of the document contents.
    return {
        name: fact.fact_id
        for name, fact in facts.items()
        if name in {"source", "received_or_generated_at", "document_type", "hash"}
    }


def _reclassify(
    rt,
    request_id,
    *,
    by,
    collateral_id,
    completion_evidence=None,
    cash_flow_evidence=None,
    underwriting_criterion=None,
    current_exposure=None,
    weight_basis=None,
):
    if not isinstance(by, str) or not by.strip():
        raise FactError("An authorized decision maker is required.")
    request = rt.conn.execute("SELECT application_id FROM credit_request WHERE id=?", (request_id,)).fetchone()
    if request is None:
        raise FactError("The credit request does not exist.")
    loans = rt.conn.execute(
        "SELECT l.id,s.content FROM loan l JOIN origination_snapshot s ON s.loan_id=l.id WHERE l.credit_request_id=?",
        (request_id,),
    ).fetchall()
    if len(loans) != 1:
        raise FactError("A single documented booked loan is required.")
    try:
        snapshot = json.loads(loans[0]["content"])
        amount = Decimal(str(snapshot["term_sets"]["booked"]["amount"]))
        if snapshot["credit_request_id"] != request_id or not amount.is_finite() or amount <= 0:
            raise ValueError
    except (ValueError, TypeError, KeyError, InvalidOperation):
        raise FactError("The booked exposure is not established.") from None
    links = rt.conn.execute(
        "SELECT id FROM collateral_link WHERE credit_request_id=? AND collateral_id=?", (request_id, collateral_id)
    ).fetchall()
    booked_collateral = snapshot.get("collateral")
    if not isinstance(booked_collateral, list) or not any(
        saved.get("link_id") == link["id"] and saved.get("collateral_id") == collateral_id
        for link in links
        for saved in booked_collateral
        if isinstance(saved, dict)
    ):
        raise FactError("Select the financed collateral on the booked request.")
    prior = determinations.current(rt.conn, "AR-19", request_id)
    if (
        prior is None
        or prior.outcome != "hvcre"
        or determinations.effective_outcome(rt.conn, "AR-19", request_id) != "hvcre"
    ):
        raise FactError("An existing HVCRE determination is required.")
    try:
        if (
            not isinstance(current_exposure, dict)
            or current_exposure.get("loan_id") != loans[0]["id"]
            or current_exposure.get("credit_request_id") != request_id
        ):
            raise ValueError
        if date.fromisoformat(current_exposure["as_of"]) != rt.clock.today():
            raise ValueError
        principal = Decimal(str(current_exposure["outstanding_principal"]))
        undisbursed = Decimal(str(current_exposure["undisbursed"]))
        if (
            not principal.is_finite()
            or not undisbursed.is_finite()
            or principal < 0
            or undisbursed < 0
            or principal + undisbursed <= 0
        ):
            raise ValueError
    except (KeyError, ValueError, TypeError, InvalidOperation):
        raise FactError(
            "Current scoped exposure needs a dated principal, undisbursed amount and existing document."
        ) from None
    document_versions = {}
    for label, item in (("completion", completion_evidence), ("cash_flow", cash_flow_evidence)):
        if (
            not isinstance(item, dict)
            or item.get("credit_request_id") != request_id
            or item.get("collateral_id") != collateral_id
        ):
            raise FactError("Both findings need scoped supporting evidence.")
        try:
            observed = datetime.fromisoformat(item["observed_at"])
            if observed.tzinfo is None or observed > rt.clock.now():
                raise ValueError
        except (KeyError, ValueError, TypeError):
            raise FactError("Evidence must be dated no later than the decision.") from None
        if label == "cash_flow" and not has_observed_cash_flow(item, observed):
            raise FactError("Cash flow evidence needs an observed property income period, not projections alone.")
        document_versions[label] = _document_versions(rt, item.get("document_id"))
    document_versions["exposure"] = _document_versions(rt, current_exposure.get("document_id"))
    if (
        not isinstance(underwriting_criterion, dict)
        or not underwriting_criterion.get("reference")
        or not underwriting_criterion.get("version")
    ):
        raise FactError("Give the permanent-financing criterion and its version.")
    if (
        completion_evidence.get("substantially_complete") is not True
        or cash_flow_evidence.get("supports_debt_service") is not True
        or cash_flow_evidence.get("supports_expenses") is not True
        or cash_flow_evidence.get("criterion_reference") != underwriting_criterion["reference"]
        or cash_flow_evidence.get("criterion_version") != underwriting_criterion["version"]
    ):
        raise FactError("Both findings must be attested under the selected criterion.")
    if weight_basis is not None and (
        not isinstance(weight_basis, dict)
        or weight_basis.get("exposure_class") != "ordinary_corporate"
        or weight_basis.get("other_subpart_d_treatment") is not False
        or not isinstance(weight_basis.get("source"), str)
        or not weight_basis["source"].strip()
        or weight_basis.get("as_of") != rt.clock.today().isoformat()
    ):
        raise FactError("Give a supported current corporate weight basis or omit it.")
    now = rt.clock.now()
    with transaction(rt.conn):
        rid = create_row(rt, "hvcre_reclassification", by=by, parents={"credit_request_id": request_id})
        values = {
            "collateral_id": collateral_id,
            "completion_finding": "Y",
            "completion_evidence": completion_evidence,
            "cash_flow_finding": "Y",
            "cash_flow_evidence": cash_flow_evidence,
            "underwriting_criterion": underwriting_criterion,
            "current_exposure": {**current_exposure, "document_fact_ids": document_versions["exposure"]},
            "approved_by": by,
            "decided_at": now,
            "prior_determination_id": str(prior.determination_id),
        }
        for key, label in (("completion_evidence", "completion"), ("cash_flow_evidence", "cash_flow")):
            values[key] = {**values[key], "document_fact_ids": document_versions[label]}
        for field, value in values.items():
            doc = value.get("document_id") if isinstance(value, dict) else None
            rt.store.set(
                "hvcre_reclassification",
                rid,
                field,
                value,
                source="staff_observed",
                collected_by=by,
                supporting_document_id=doc,
            )
        if weight_basis is not None:
            rt.store.set(
                "hvcre_reclassification",
                rid,
                "post_reclassification_weight_basis",
                weight_basis,
                source="staff_observed",
                collected_by=by,
            )
        record_event(
            rt,
            request["application_id"],
            "EV-20",
            by=by,
            occurred_at=now,
            evidence=[
                completion_evidence["document_id"],
                cash_flow_evidence["document_id"],
                current_exposure["document_id"],
            ],
            payload={
                "credit_request_id": request_id,
                "reclassification_id": rid,
                "prior_determination_id": str(prior.determination_id),
            },
        )
        run_rules(rt, request["application_id"], by=by)
        new = determinations.current(rt.conn, "AR-19", request_id)
        if new is None or new.outcome != "not_hvcre" or new.details.get("exclusion") != "reclassified":
            raise FactError("Reclassification could not be verified.")
    return {"reclassification_id": rid, "risk_weight_pct": new.details["risk_weight_pct"]}


@implements("150", "EV-20")
def reclassify(rt, request_id, **kwargs):
    """Reserve the request and check all mutable evidence inside one transaction."""
    with transaction(rt.conn):
        # Reserve the row for writing without changing its value, before reading current evidence.
        rt.conn.execute("UPDATE credit_request SET id=id WHERE id=?", (request_id,))
        return _reclassify(rt, request_id, **kwargs)


def reclassifications(rt, request_id):
    """Read only recorded event-backed acts and the current determination, preserving history."""
    from los.rules.sources import DatabaseSource

    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    current = determinations.current(rt.conn, "AR-19", request_id)
    effective = determinations.effective_outcome(rt.conn, "AR-19", request_id)
    records = rt.conn.execute(
        "SELECT id FROM hvcre_reclassification WHERE credit_request_id=? ORDER BY created_at,rowid", (request_id,)
    ).fetchall()
    items = []
    for row in records:
        rid = row["id"]
        event = source.reclassification_event(request_id, rid)
        if not event:
            continue
        facts = {name: fact.value for name, fact in rt.store.current("hvcre_reclassification", rid).items()}
        if (
            str(facts.get("prior_determination_id")) != event["prior_determination_id"]
            or facts.get("approved_by") != event["recorded_by"]
            or not isinstance(facts.get("decided_at"), datetime)
            or facts["decided_at"].isoformat() != event["occurred_at"]
        ):
            continue
        applied = bool(
            current
            and current.outcome == "not_hvcre"
            and effective == "not_hvcre"
            and current.details.get("exclusion") == "reclassified"
            and f"hvcre_reclassification:{rid}:prior_determination_id" in current.facts_read
        )
        items.append(
            {
                "reclassification_id": rid,
                "event_id": event["event_id"],
                "decided_at": event["occurred_at"],
                "approved_by": event["recorded_by"],
                "prior_determination_id": event["prior_determination_id"],
                "prior_outcome": "hvcre",
                "current_outcome": current.outcome if applied else None,
                "current_risk_weight_pct": current.details.get("risk_weight_pct") if applied else None,
                "current_result_available": applied,
            }
        )
    return {"credit_request_id": request_id, "items": items}

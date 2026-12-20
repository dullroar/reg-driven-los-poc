"""Scoped military lending evidence; staff attestations do not perform an MLA lookup."""

from datetime import datetime, timedelta

from los.db.connection import transaction
from los.errors import FactError
from los.operations.registry import Call, NotFound, operation
from los.rules.mla_order_period import longer_than_thirty_days
from los.spec import implements
from los.workflow.events import events_of, record_event, register_event_type

register_event_type("mla_purchase_attested_draft", "Staff reviewed a scoped secured-asset purchase.")
register_event_type("mla_own_status_attested_draft", "Staff reviewed a scoped active-duty order.")
register_event_type("mla_check_attested_draft", "A staff member records a scoped military status source.")
register_event_type("mla_transaction_attested_draft", "A staff member records scoped credit terms for MLA review.")


def _request(call):
    app, request = call.path["application_id"], call.path["credit_request_id"]
    row = call.rt.conn.execute("SELECT application_id FROM credit_request WHERE id=?", (request,)).fetchone()
    if row is None or row["application_id"] != app:
        raise NotFound("There is no such credit request on this application.")
    return app, request


def _doc(rt, document):
    if rt.conn.execute("SELECT 1 FROM document WHERE id=?", (document,)).fetchone() is None:
        raise FactError("The source document must exist.")


def _instant(value, now):
    try:
        out = value if isinstance(value, datetime) else datetime.fromisoformat(value)
        if out.tzinfo is None or out.utcoffset() is None or out > now:
            raise ValueError
        return out
    except (ValueError, TypeError):
        raise FactError("The check time needs a valid offset and cannot be in the future.") from None


def _event(call, kind, payload, document, when=None, extra_documents=()):
    app, _ = _request(call)
    _doc(call.rt, document)
    for extra in extra_documents:
        _doc(call.rt, extra)
    evidence = tuple(dict.fromkeys((document, *extra_documents)))
    prior = next(
        (
            e
            for e in events_of(call.rt, app, kind)
            if e.payload == payload and e.evidence_document_ids == evidence and (when is None or e.occurred_at == when)
        ),
        None,
    )
    return prior or record_event(
        call.rt, app, kind, by=call.user["user_id"], occurred_at=when, payload=payload, evidence=list(evidence)
    )


@operation(
    "mla_draft.check",
    "POST",
    "/applications/{application_id}/credit-requests/{credit_request_id}/mla/checks",
    summary="Record military status source",
    roles=("loan_officer", "underwriter", "compliance"),
    body={
        "party_id": "Id",
        "method": "Text",
        "result": "Text",
        "checked_at": "Timestamp",
        "source_document_id": "Id",
        "source_reference": "Text",
    },
)
@implements("241", "AR-21")
def record_check(call: Call) -> dict:
    """Record an unverified staff source or explicitly fictional check for a named application party."""
    app, request = _request(call)
    b = call.body
    if not call.rt.conn.execute(
        "SELECT 1 FROM application_party WHERE application_id=? AND party_id=?", (app, b["party_id"])
    ).fetchone():
        raise FactError("The consumer must belong to this application.")
    if (
        b["method"] not in ("simulation", "dmdc", "nationwide_cra", "other")
        or b["result"] not in ("covered", "not_covered", "unknown")
        or not b["source_reference"].strip()
    ):
        raise FactError("Supply a supported method, result and source.")
    at = _instant(b["checked_at"], call.rt.clock.now())
    with transaction(call.rt.conn):
        receipt = call.rt.store.get("application", app, "received_at")
        anchor = None
        if receipt and isinstance(receipt.value, datetime) and receipt.value.utcoffset() is not None:
            anchor = {"fact_id": receipt.fact_id, "at": receipt.value.isoformat()}
        event = _event(
            call,
            "mla_check_attested_draft",
            {
                "credit_request_id": request,
                "party_id": b["party_id"],
                "method": b["method"],
                "result": b["result"],
                "source_reference": b["source_reference"],
                "receipt_anchor": anchor,
            },
            b["source_document_id"],
            at,
        )
        from los.rules.engine import run_rules

        run_rules(call.rt, app)
    return {"check_event_id": event.event_id}


@operation(
    "mla_draft.own_status",
    "POST",
    "/applications/{application_id}/credit-requests/{credit_request_id}/mla/own-status",
    summary="Record a reviewed active-duty order",
    roles=("loan_officer", "underwriter", "compliance"),
    body={
        "party_id": "Id",
        "authority": "Text",
        "order_start": "Timestamp",
        "order_end": "Timestamp",
        "source_document_id": "Id",
        "source_reference": "Text",
    },
)
@implements("240", "241", "AR-21")
def own_status(call: Call) -> dict:
    """Record a staff review; this is not a safe harbor or independent document authentication."""
    app, request = _request(call)
    b = call.body
    links = call.rt.conn.execute(
        "SELECT id FROM application_party WHERE application_id=? AND party_id=?", (app, b["party_id"])
    ).fetchall()
    if not any(
        (role := call.rt.store.get("application_party", link[0], "role"))
        and role.value in ("applicant", "co_applicant", "borrower", "co_borrower")
        and (liability := call.rt.store.get("application_party", link[0], "liability"))
        and liability.value == "primary"
        for link in links
    ):
        raise FactError("The order must name a primary applicant on this application.")
    if b["authority"] not in ("title_10", "title_14", "title_32") or not b["source_reference"].strip():
        raise FactError("Document a supported active-duty order and its source.")
    start = _instant(b["order_start"], call.rt.clock.now())
    end = b["order_end"] if isinstance(b["order_end"], datetime) else datetime.fromisoformat(b["order_end"])
    if (
        end.tzinfo is None
        or end.utcoffset() is None
        or not longer_than_thirty_days(start, end)
        or end <= call.rt.clock.now()
    ):
        raise FactError("The active-duty order must exceed 30 days and cover the current time.")
    payload = {
        "credit_request_id": request,
        "party_id": b["party_id"],
        "authority": b["authority"],
        "order_start": start.isoformat(),
        "order_end": end.isoformat(),
        "source_reference": b["source_reference"],
        "method": "own_method",
        "result": "covered",
    }
    with transaction(call.rt.conn):
        event = _event(call, "mla_own_status_attested_draft", payload, b["source_document_id"])
        from los.rules.engine import run_rules

        run_rules(call.rt, app)
    return {"status_event_id": event.event_id}


@operation(
    "mla_draft.purchase",
    "POST",
    "/applications/{application_id}/credit-requests/{credit_request_id}/mla/purchase",
    summary="Record secured purchase evidence",
    roles=("loan_officer", "underwriter", "compliance"),
    body={
        "collateral_link_id": "Id",
        "collateral_id": "Id",
        "purchase_date": "Text",
        "purchase_price": "Text",
        "cash_out": "Bool",
        "purpose": "Text",
        "source_document_id": "Id",
        "source_reference": "Text",
    },
)
@implements("240", "AR-21")
def purchase(call: Call) -> dict:
    """Record a staff-reviewed purchase and the exact source versions; not document authentication."""
    from los.rules.base import RuleContext
    from los.rules.mla_asset_purchase_draft import proves, snapshot
    from los.rules.sources import DatabaseSource

    app, request = _request(call)
    b = call.body
    with transaction(call.rt.conn):
        _doc(call.rt, b["source_document_id"])
        ctx = RuleContext(DatabaseSource(call.rt.conn, call.rt.catalog, call.rt.params), call.rt.clock.today())
        payload = {k: v for k, v in b.items() if k != "source_document_id"}
        payload["credit_request_id"] = request
        payload["scope_snapshot"] = snapshot(ctx, request)
        if not proves(ctx, request, payload):
            raise FactError("The purchase and security scope must match the current request and allocations.")
        event = _event(call, "mla_purchase_attested_draft", payload, b["source_document_id"])
        from los.rules.engine import run_rules

        run_rules(call.rt, app)
    return {"purchase_event_id": event.event_id}


@operation(
    "mla_draft.transaction",
    "POST",
    "/applications/{application_id}/credit-requests/{credit_request_id}/mla/transaction",
    summary="Record credit scope evidence",
    roles=("loan_officer", "underwriter", "compliance"),
    body={
        "purpose": "Text",
        "financed_object": "Text",
        "secured_object": "Text",
        "cash_out": "Bool",
        "reg_z_disclosures_apply": "Bool",
        "consumer_credit": "Bool",
        "written_installment_count": "Int?",
        "written_agreement_document_id": "Id?",
        "title_evidence_document_id": "Id?",
        "source_document_id": "Id",
        "source_reference": "Text",
    },
)
@implements("240", "AR-21")
def record_transaction(call: Call) -> dict:
    """Record scoped staff-attested transaction facts; no source document is authenticated."""
    app, request = _request(call)
    b = call.body
    if not b["source_reference"].strip():
        raise FactError("Document the credit source.")
    personal = b["purpose"] == "personal_loan"
    if personal:
        if (
            b["financed_object"]
            or type(b.get("written_installment_count")) is not int
            or b["written_installment_count"] <= 4
            or not b.get("written_agreement_document_id")
        ):
            raise FactError("Document the written installment agreement.")
    elif b["purpose"] not in ("vehicle_purchase", "personal_property_purchase") or not all(
        b[k].strip() for k in ("financed_object", "secured_object")
    ):
        raise FactError("Document the credit purpose and objects.")
    payload = {k: v for k, v in b.items() if k != "source_document_id"}
    payload["credit_request_id"] = request
    with transaction(call.rt.conn):
        from los.rules import mla_personal_scope
        from los.rules.base import RuleContext
        from los.rules.sources import DatabaseSource

        ctx = RuleContext(DatabaseSource(call.rt.conn, call.rt.catalog, call.rt.params), call.rt.clock.today())
        payload["scope_snapshot"] = mla_personal_scope.snapshot(ctx, request)
        extras = ()
        if personal:
            if not mla_personal_scope.current(ctx, request, payload):
                raise FactError("The written agreement does not match the current credit and security terms.")
            if b["secured_object"]:
                title = b.get("title_evidence_document_id")
                if not title or title in (b["written_agreement_document_id"], b["source_document_id"]):
                    raise FactError("Provide a separate recorded title document for the owned vehicle.")
                title_type = call.rt.store.get("document", title, "document_type")
                if title_type is None or title_type.value != "title_evidence":
                    raise FactError("The vehicle title source must be recorded as title evidence.")
                payload["title_document_type_fact_id"] = title_type.fact_id
                extras = (b["written_agreement_document_id"], title)
            else:
                extras = (b["written_agreement_document_id"],)
        event = _event(call, "mla_transaction_attested_draft", payload, b["source_document_id"], extra_documents=extras)
        from los.rules.engine import run_rules

        run_rules(call.rt, app)
    return {"transaction_event_id": event.event_id}


def _mortgage(rt, request):
    rows = rt.conn.execute(
        "SELECT id,collateral_id FROM collateral_link WHERE credit_request_id=?", (request,)
    ).fetchall()
    for row in rows:
        pos = rt.store.get("collateral_link", row["id"], "lien_position")
        kind = rt.store.get("collateral", row["collateral_id"], "collateral_type")
        units = rt.store.get("collateral", row["collateral_id"], "residential_units")
        present = rt.store.get("collateral", row["collateral_id"], "has_structure")
        if (
            pos
            and type(pos.value) is int
            and pos.value > 0
            and kind
            and kind.value == "dwelling_1_4"
            and present
            and present.value == "Y"
            and units
            and type(units.value) is int
            and 1 <= units.value <= 4
        ):
            return {
                "collateral_link_id": row["id"],
                "lien_fact_id": pos.fact_id,
                "type_fact_id": kind.fact_id,
                "structure_fact_id": present.fact_id,
                "units_fact_id": units.fact_id,
            }
    return None


def _check_timing(event):
    """Use the captured receipt version only as context, never as safe-harbor proof."""
    result = {
        "problem": "application_receipt_unavailable",
        "anchor_basis": "recorded_application_receipt_not_verified_initiation",
        "anchor_fact_id": None,
        "within_30_days_before_recorded_receipt": None,
    }
    anchor = event.payload.get("receipt_anchor")
    if not isinstance(anchor, dict) or not anchor.get("fact_id"):
        return result
    try:
        receipt = datetime.fromisoformat(anchor["at"])
    except (KeyError, TypeError, ValueError):
        return result
    checked = event.occurred_at
    if checked.utcoffset() is None or receipt.utcoffset() is None:
        return result
    lower = receipt - timedelta(days=30)
    result["anchor_fact_id"] = anchor["fact_id"]
    result["within_30_days_before_recorded_receipt"] = lower <= checked <= receipt
    if checked < lower:
        result["problem"] = "outside_30_days_before_recorded_receipt"
    elif checked > receipt:
        result["problem"] = "later_check_processing_not_established"
    elif event.payload.get("method") not in ("dmdc", "nationwide_cra"):
        result["problem"] = "not_a_safe_harbor_method"
    else:
        result["problem"] = "method_not_independently_verified"
    return result


@operation(
    "mla_draft.assess",
    "GET",
    "/applications/{application_id}/credit-requests/{credit_request_id}/mla",
    summary="Inspect military lending evidence",
    roles=("loan_officer", "customer_service_rep", "underwriter", "approver", "closer", "compliance", "examiner"),
)
@implements("240", "241", "AR-21")
def assess(call: Call) -> dict:
    """Inspect current scope and source-labeled screening evidence for one request."""
    app, request = _request(call)
    rt = call.rt
    mortgage = _mortgage(rt, request)
    transactions = [
        e for e in events_of(rt, app, "mla_transaction_attested_draft") if e.payload.get("credit_request_id") == request
    ]
    checks = [
        e for e in events_of(rt, app, "mla_check_attested_draft") if e.payload.get("credit_request_id") == request
    ]
    # This does not establish a negative: no captured request-wide security completeness.
    scope = "excluded_mortgage" if mortgage else "potentially_covered_review" if transactions else "review"
    bureau = [
        e for e in events_of(rt, app, "mla_fictional_bureau_indicator") if e.payload.get("credit_request_id") == request
    ]
    return {
        "transaction_scope": scope,
        "mortgage_basis": mortgage,
        "checks": [
            {
                "event_id": e.event_id,
                **{key: value for key, value in e.payload.items() if key != "receipt_anchor"},
                "checked_at": e.occurred_at.isoformat(),
                "source_document_id": e.evidence_document_ids[0],
                "recorded_by": e.recorded_by,
                "confidence": "simulated" if e.payload["method"] == "simulation" else "unverified_staff_attestation",
                "safe_harbor": "not_established",
                "timing": _check_timing(e),
            }
            for e in checks
        ]
        + [
            {
                "event_id": e.event_id,
                **e.payload,
                "checked_at": e.occurred_at.isoformat(),
                "confidence": "simulated",
                "safe_harbor": "not_established",
                "recorded_by": e.recorded_by,
            }
            for e in bureau
        ],
    }


register_event_type(
    "mla_mapr_attested_draft", "Staff documented a proposed regular MAPR schedule and charge inventory."
)


@operation(
    "mla_draft.mapr_evidence",
    "POST",
    "/applications/{application_id}/credit-requests/{credit_request_id}/mla/mapr-evidence",
    summary="Record a documented MAPR schedule for review",
    roles=("loan_officer", "underwriter", "compliance"),
    body={
        "terms": "Object",
        "months": "Int",
        "fee_inventory": "List",
        "document_id": "Id",
        "source_reference": "Text",
        "advance_on": "Date",
    },
)
def mapr_evidence(call: Call) -> dict:
    """Staff-attested complete fee inventory, not external verification or an MLA determination."""
    from datetime import date

    from los.calc.mapr_wrapper_private import KINDS
    from los.workflow.decision import normalize_proposed_terms

    app, req = _request(call)
    b = call.body
    _doc(call.rt, b["document_id"])
    if not isinstance(b["source_reference"], str) or not b["source_reference"].strip():
        raise FactError("Identify the reviewed contract and fee inventory.")
    terms = normalize_proposed_terms({req: b["terms"]})
    if not terms or b["months"] != 1 or not isinstance(b["fee_inventory"], list):
        raise FactError("This assessment supports one monthly payment and a documented fee inventory.")
    known = [
        r["id"] for r in call.rt.conn.execute("SELECT id FROM fee WHERE credit_request_id=? ORDER BY rowid", (req,))
    ]
    supplied = b["fee_inventory"]
    if (
        any(
            not isinstance(item, dict) or set(item) != {"fee_id", "kind", "source_document_id", "timing"}
            for item in supplied
        )
        or sorted(item["fee_id"] for item in supplied) != known
    ):
        raise FactError("Document each current fee once for this credit request.")
    fees = []
    for item in supplied:
        if item["kind"] not in KINDS - {"application_fee"} or item["timing"] != "prepaid_from_proceeds":
            raise FactError("Document a supported prepaid charge. Application fees need a lender classification.")
        _doc(call.rt, item["source_document_id"])
        fee_id = item["fee_id"]
        amount = call.rt.store.get("fee", fee_id, "amount")
        if amount is None:
            raise FactError("The fee amount needs evidence.")
        versions = {
            r["attribute"]: r["fact_id"]
            for r in call.rt.conn.execute(
                "SELECT attribute, fact_id FROM fact WHERE entity='fee' AND entity_id=? AND superseded_at IS NULL",
                (fee_id,),
            )
        }
        fees.append({**item, "amount": str(amount.value), "versions": versions})
    try:
        start = b["advance_on"] if isinstance(b["advance_on"], date) else date.fromisoformat(b["advance_on"])
        y, m = divmod(start.year * 12 + start.month, 12)
        due = date(y, m + 1, start.day)
        if (
            start.day > 28
            or terms[req]["first_payment_date"] != due.isoformat()
            or terms[req]["maturity_date"] != due.isoformat()
            or terms[req]["payment_frequency"] != "monthly"
        ):
            raise ValueError
    except (ValueError, TypeError):
        raise FactError("The documented single advance and payment must be one regular month apart.") from None
    payload = {
        "credit_request_id": req,
        "terms": terms[req],
        "months": 1,
        "advance_on": start.isoformat(),
        "fee_ids": known,
        "fees": fees,
        "document_id": b["document_id"],
        "source_reference": b["source_reference"],
    }
    docs = tuple(dict.fromkeys([b["document_id"]] + [fee["source_document_id"] for fee in fees]))
    with transaction(call.rt.conn):
        event = next(
            (
                e
                for e in reversed(events_of(call.rt, app, "mla_mapr_attested_draft"))
                if e.payload.get("credit_request_id") == req
            ),
            None,
        )
        if event is None or event.payload != payload or event.evidence_document_ids != docs:
            event = record_event(
                call.rt, app, "mla_mapr_attested_draft", by=call.user["user_id"], payload=payload, evidence=list(docs)
            )
            from los.rules.engine import run_rules

            run_rules(call.rt, app)
    return {"event_id": event.event_id, "verification": "staff_attested_not_independently_authenticated"}


@operation(
    "mla_draft.mapr_assessment",
    "GET",
    "/applications/{application_id}/credit-requests/{credit_request_id}/mla/mapr-assessment",
    summary="Read the military lending rate assessment",
    roles=("loan_officer", "customer_service_rep", "underwriter", "approver", "closer", "compliance", "examiner"),
)
def mapr_assessment(call: Call) -> dict:
    """Read-only, scope-specific calculation from current documented evidence."""
    from los.workflow.gates.mla_coverage_draft import coverage_evaluation
    from los.workflow.gates.mla_mapr_draft import assessed_quote
    from los.workflow.terms import current_terms

    app, req = _request(call)
    coverage, consumer_review = coverage_evaluation(call.rt, app, req)
    if coverage == "not_covered":
        return {
            "status": "not_applicable",
            "basis": None,
            "mapr": None,
            "consumer_review": False,
            "reason": "The current credit request is outside the modeled military lending scope.",
        }
    if coverage != "covered":
        return {
            "status": "review",
            "basis": None,
            "mapr": None,
            "consumer_review": consumer_review,
            "reason": "The current military lending coverage needs review.",
        }
    basis = "executed"
    terms = current_terms(call.rt, req, "executed")
    if terms is None:
        basis = "approved"
        terms = current_terms(call.rt, req, "approved")
    if terms is None:
        basis = "documented_offer"
        event = next(
            (
                e
                for e in reversed(events_of(call.rt, app, "mla_mapr_attested_draft"))
                if e.payload.get("credit_request_id") == req
            ),
            None,
        )
        terms = event.payload.get("terms") if event else None
    result = assessed_quote(call.rt, app, req, {req: terms} if terms else None)
    if result is None or result.status == "review":
        return {
            "status": "review",
            "basis": basis if terms else None,
            "mapr": None,
            "consumer_review": consumer_review,
            "reason": "The current terms or rate evidence need review.",
        }
    return {
        "status": result.status,
        "basis": basis,
        "mapr": str(result.display_percent),
        "consumer_review": consumer_review,
        "reason": "Staff-attested rate assessment; source records have not been independently authenticated.",
    }


register_event_type("mla_terms_attested_draft", "Staff documented an exact offer or executed note for MLA term review.")


@operation(
    "mla_draft.terms_evidence",
    "POST",
    "/applications/{application_id}/credit-requests/{credit_request_id}/mla/terms-evidence",
    summary="Record documented military lending contract clauses",
    roles=("loan_officer", "underwriter", "compliance"),
    body={
        "stage": "Text",
        "terms": "Object?",
        "term_set_id": "Int?",
        "document_id": "Id",
        "source_reference": "Text",
        "clauses": "Object",
    },
)
def terms_evidence(call: Call) -> dict:
    """A staff-reviewed note, not independently verified or a legal conclusion."""
    from los.workflow.decision import normalize_proposed_terms

    app, req = _request(call)
    b = call.body
    _doc(call.rt, b["document_id"])
    if not isinstance(b["source_reference"], str) or not b["source_reference"].strip():
        raise FactError("Identify the reviewed contract document.")
    allowed = {
        "waiver_legal_recourse",
        "mandatory_arbitration",
        "onerous_legal_notice",
        "unreasonable_legal_action_notice",
        "prepayment_prohibited",
        "prepayment_penalty",
        "required_allotment",
        "account_access",
        "vehicle_title_security",
        "same_creditor_rollover",
        "payday_creditor",
        "bank_savings_or_credit_union",
        "prior_covered",
        "rollover_action",
        "other_law_permits",
        "eft_is_repayment",
        "deposit_is_eligibility_condition",
        "account_established_with_credit",
        "funds_deposited_after_extension",
        "borrower_controls_payment",
        "military_or_service_relief_society",
    }
    if not isinstance(b["clauses"], dict) or not set(b["clauses"]) <= allowed:
        raise FactError("Use the supported contract clause fields.")
    stage = b["stage"]
    if stage == "offer":
        if "term_set_id" in b or "terms" not in b:
            raise FactError("Supply the exact proposed terms.")
        terms = normalize_proposed_terms({req: b["terms"]})
        if not terms:
            raise FactError("The proposed terms are incomplete.")
        snapshot = terms[req]
        term_id = None
    elif stage == "executed":
        term_id = b.get("term_set_id")
        row = call.rt.conn.execute(
            "SELECT * FROM term_set WHERE credit_request_id=? AND stage='executed' ORDER BY term_set_id DESC LIMIT 1",
            (req,),
        ).fetchone()
        if row is None or term_id != row["term_set_id"] or "terms" in b:
            raise FactError("Select the current executed term set for this credit request.")
        snapshot = None
    else:
        raise FactError("Choose offer or executed terms.")
    payload = {
        "credit_request_id": req,
        "stage": stage,
        "terms": snapshot,
        "term_set_id": term_id,
        "document_id": b["document_id"],
        "source_reference": b["source_reference"],
        "clauses": b["clauses"],
    }
    with transaction(call.rt.conn):
        event = _event(call, "mla_terms_attested_draft", payload, b["document_id"])
    return {"event_id": event.event_id, "verification": "staff_attested_not_independently_authenticated"}

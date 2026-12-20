"""Closing, disbursement and booking: the last three acts of origination (specification 3.13, 7.3, IC-3).

- `consummate` runs G-05, writes EV-16, creates one `loan` for each credit request and moves the application to
  `consummated`.
- `authorize_disbursement`, `change_payee` and `release_disbursement` carry the disbursement. A release runs G-06,
  writes EV-17 and moves the application to `funded` on the first release.
- `book` records the booked terms and the classification, runs G-07, writes the origination snapshot, writes EV-18
  and moves the application to `booked` when all its loans are booked.

Each function that has a gate refuses with `ControlError` and the blockers when the gate fails. It writes nothing
in that case. Only these functions write EV-16, EV-17 and EV-18.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import date, datetime
from decimal import Decimal
from typing import Any
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.db.connection import transaction
from los.errors import ControlError, FactError, WorkflowError
from los.rules import determinations
from los.runtime import Runtime
from los.spec import implements
from los.types import money, new_id
from los.workflow.events import events_of, record_event, register_event_type
from los.workflow.gates import GateResult, check
from los.workflow.gates.g05_g07 import fact_value, links_of, loan_request, request_ids  # registers G-05 to G-07
from los.workflow.states import status_of, transition
from los.workflow.terms import STAGES, current_terms, record_terms

TOLERANCE_OCCURRENCE = "tolerance_cure_occurrence"
register_event_type(TOLERANCE_OCCURRENCE, "Request-scoped tolerance cure occurrence at consummation")
CONSUMMATION_EVENT = "EV-16"
DISBURSEMENT_EVENT = "EV-17"
BOOKING_EVENT = "EV-18"
SOURCE = "system_derived"
ENTERED = "staff_observed"
CLASSIFICATION_FIELDS = ("gl_account_map", "call_report_category", "cecl_segment", "risk_weight")
HVCRE = "hvcre"
HVCRE_RISK_WEIGHT = "hvcre_risk_weight_pct"


def _refuse(gate_id: str, result: GateResult) -> None:
    if not result.passed:
        text = "; ".join(f"{b.code}: {b.text}" for b in result.blockers)
        raise ControlError(f"The gate {gate_id} blocks: {text}", spec_ids=(gate_id,))


def _require_user(by: str) -> None:
    if not by:
        raise FactError("Say who did the act (by).")


def _application_of_loan(rt: Runtime, loan_id: str) -> tuple[str, str]:
    found = loan_request(rt, loan_id)
    if found is None:
        raise WorkflowError(f"The loan '{loan_id}' does not exist.")
    return found


def _application_of_disbursement(rt: Runtime, disbursement_id: str) -> tuple[str, str]:
    row = rt.conn.execute("SELECT loan_id FROM disbursement WHERE id = ?", (disbursement_id,)).fetchone()
    if row is None:
        raise WorkflowError(f"The disbursement '{disbursement_id}' does not exist.")
    return row["loan_id"], _application_of_loan(rt, row["loan_id"])[1]


def _at(rt: Runtime, day: date) -> datetime:
    now = rt.clock.now()
    return datetime.combine(day, now.timetz())


# -- terms and consummation -----------------------------------------------------------------------


def record_executed_terms(rt: Runtime, credit_request_id: str, terms: dict[str, Any], *, by: str) -> int:
    """Record the terms of the executed documents. Return the ID of the term set."""
    return record_terms(rt, credit_request_id, "executed", terms, by=by)


@implements("G-05", "201")
def consummate(rt: Runtime, application_id: str, *, by: str, consummation_date: date) -> list[str]:
    """Consummate the loans of an application. Return the loan IDs, one for each credit request.

    After commitment acceptance, run G-05. Then write EV-16, create the loans and move to `consummated`.
    """
    _require_user(by)
    status = status_of(rt, application_id)
    if status != "closing_prep":
        raise WorkflowError(
            f"The application is '{status}'. Consummation needs 'closing_prep' after commitment acceptance."
        )
    if consummation_date > rt.clock.today():
        raise WorkflowError("Consummation cannot be recorded for a future date.")
    when = _at(rt, consummation_date)
    from los.services.atr import act_evidence
    from los.services.tolerance import preview as tolerance_preview

    loan_ids: list[str] = []
    with transaction(rt.conn):
        _refuse("G-05", check(rt, "G-05", application_id, consummation_date=consummation_date, consummation_at=when))
        requests = request_ids(rt, application_id)
        atr_evidence = act_evidence(rt, requests, at=when)
        tolerance_results = {}
        for request in requests:
            result = tolerance_preview(rt, application_id, request, at=when, require_final=True)
            tolerance_results[request] = (
                {
                    "zero_excess": str(result.zero_excess),
                    "group_excess": str(result.group_excess),
                    "credit_excess": str(result.credit_excess),
                    "refund": str(result.refund),
                    "zero_charge_excesses": {key: str(value) for key, value in result.zero_charge_excesses.items()},
                }
                if result is not None
                else None
            )
        close = record_event(
            rt,
            application_id,
            CONSUMMATION_EVENT,
            by=by,
            occurred_at=when,
            payload={
                "consummation_date": consummation_date.isoformat(),
                "tolerance_results": tolerance_results,
                **({"atr_evidence": atr_evidence} if atr_evidence else {}),
            },
        )
        for request, result in tolerance_results.items():
            if result is not None and Decimal(result["refund"]) > 0:
                record_event(
                    rt,
                    application_id,
                    TOLERANCE_OCCURRENCE,
                    by=by,
                    occurred_at=when,
                    payload={
                        "credit_request_id": request,
                        "subject_id": request,
                        "consummation_event_id": close.event_id,
                        "refund": result["refund"],
                    },
                )
        for credit_request_id in requests:
            loan_id = new_id()
            rt.conn.execute(
                "INSERT INTO loan (id, credit_request_id, created_at, created_by) VALUES (?, ?, ?, ?)",
                (loan_id, credit_request_id, rt.clock.now().isoformat(), by),
            )
            rt.store.set("loan", loan_id, "loan_id", loan_id, source=SOURCE, collected_by=by)
            rt.store.set("loan", loan_id, "consummated_at", when, source=SOURCE, collected_by=by)
            loan_ids.append(loan_id)
        transition(rt, application_id, "consummated", by=by, reason="consummation")
    return loan_ids


# -- disbursement ---------------------------------------------------------------------------------


@implements("203")
def authorize_disbursement(
    rt: Runtime,
    loan_id: str,
    amount: Any,
    payee: str,
    *,
    by: str,
    purpose_allocation_id: str | None = None,
    payee_verification: str | None = None,
    nominal: bool = False,
) -> str:
    """Authorize one disbursement of a loan. Return its ID. The authorizer is `by`."""
    _require_user(by)
    _application_of_loan(rt, loan_id)
    if not payee or not payee.strip():
        raise FactError("Name the payee.")
    value = money(amount)
    if value <= 0:
        raise FactError("The amount of a disbursement must be more than zero.")
    disbursement_id = new_id()
    with transaction(rt.conn):
        rt.conn.execute(
            "INSERT INTO disbursement (id, loan_id, created_at, created_by) VALUES (?, ?, ?, ?)",
            (disbursement_id, loan_id, rt.clock.now().isoformat(), by),
        )

        def put(attribute: str, content: Any) -> None:
            rt.store.set("disbursement", disbursement_id, attribute, content, source=ENTERED, collected_by=by)

        put("amount", value)
        put("payee", payee.strip())
        put("authorized_by", by)
        put("nominal", nominal)
        if payee_verification:
            put("payee_verification", payee_verification)
        if purpose_allocation_id:
            put("purpose_allocation_id", purpose_allocation_id)
    return disbursement_id


@implements("203")
def change_payee(
    rt: Runtime, disbursement_id: str, payee: str, *, by: str, payee_verification: str, reason: str
) -> None:
    """Change the payee of a disbursement that is not released. The new payee needs a new verification."""
    _require_user(by)
    _application_of_disbursement(rt, disbursement_id)
    if fact_value(rt, "disbursement", disbursement_id, "released_by") is not None:
        raise WorkflowError(f"The disbursement '{disbursement_id}' is released. Its payee can not change.")
    if not payee or not payee.strip() or not payee_verification or not reason:
        raise FactError("A change of payee needs the new payee, its verification and a reason.")
    with transaction(rt.conn):
        rt.store.set(
            "disbursement",
            disbursement_id,
            "payee",
            payee.strip(),
            source=ENTERED,
            collected_by=by,
            change_reason=reason,
        )
        rt.store.set(
            "disbursement",
            disbursement_id,
            "payee_verification",
            payee_verification,
            source=ENTERED,
            collected_by=by,
            change_reason=reason,
        )


@implements("G-06", "203")
def release_disbursement(rt: Runtime, disbursement_id: str, *, by: str) -> None:
    """Release a disbursement. Run G-06, write EV-17 and move the application to `funded` on the first release."""
    _require_user(by)
    loan_id, application_id = _application_of_disbursement(rt, disbursement_id)
    if fact_value(rt, "disbursement", disbursement_id, "released_by") is not None:
        raise WorkflowError(f"The disbursement '{disbursement_id}' is released already.")
    _refuse("G-06", check(rt, "G-06", application_id, disbursement_id=disbursement_id, released_by=by))
    now = rt.clock.now()
    with transaction(rt.conn):
        rt.store.set("disbursement", disbursement_id, "released_by", by, source=SOURCE, collected_by=by)
        rt.store.set("disbursement", disbursement_id, "released_at", now, source=SOURCE, collected_by=by)
        record_event(
            rt,
            application_id,
            DISBURSEMENT_EVENT,
            by=by,
            occurred_at=now,
            payload={
                "disbursement_id": disbursement_id,
                "loan_id": loan_id,
                "amount": format(fact_value(rt, "disbursement", disbursement_id, "amount"), "f"),
            },
        )
        if status_of(rt, application_id) == "consummated":
            transition(rt, application_id, "funded", by=by, reason="first release")


# -- booking --------------------------------------------------------------------------------------


def _hvcre_booking_weight(rt: Runtime, loan_id: str, application_id: str) -> Decimal:
    """Use the checked weight on the actual, authenticated consummation date."""
    from los.rules.sources import DatabaseSource
    from los.suite_data import read_los_setting

    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    if source.binding_status() == "legacy":
        found = rt.params.get(HVCRE_RISK_WEIGHT, rt.clock.today())
        if found is None:
            raise ControlError("The HVCRE risk weight needs review.", spec_ids=("AR-19",))
        return Decimal(str(found[0]))
    if source.binding_status() != "matched":
        raise ControlError("The HVCRE release needs review.", spec_ids=("AR-19",))
    fact = rt.store.get("loan", loan_id, "consummated_at")
    instant = fact.value if fact else None
    if (
        not isinstance(instant, datetime)
        or instant.utcoffset() is None
        or instant > rt.clock.now()
        or fact.source != SOURCE
    ):
        raise ControlError("The actual HVCRE origination date needs review.", spec_ids=("AR-19",))
    matches = [
        event
        for event in events_of(rt, application_id, CONSUMMATION_EVENT)
        if event.occurred_at == instant
        and event.recorded_by == fact.collected_by
        and event.occurred_at <= event.recorded_at <= rt.clock.now()
        and event.payload.get("consummation_date") == instant.astimezone(ZoneInfo(INSTITUTION_ZONE)).date().isoformat()
    ]
    if len(matches) != 1:
        raise ControlError("The actual HVCRE origination event needs review.", spec_ids=("AR-19",))
    day = instant.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
    row = read_los_setting(
        rt.conn, "hvcre.exposure.risk_weight", day, unit="percent", selector="event_date", value_type="decimal"
    )
    if (
        row is None
        or row.bundle_id != source.matched_release()
        or not isinstance(row.value, Decimal)
        or not row.value.is_finite()
        or row.value < 0
    ):
        raise ControlError("The dated HVCRE risk weight needs review.", spec_ids=("AR-19",))
    return row.value


def _set_classification(
    rt: Runtime,
    loan_id: str,
    credit_request_id: str,
    classification: Mapping[str, Any],
    by: str,
    *,
    hvcre_weight: Decimal | None = None,
):
    unknown = sorted(set(classification) - set(CLASSIFICATION_FIELDS))
    if unknown:
        raise FactError(f"The classification has unknown fields: {', '.join(unknown)}.")

    def put(attribute: str, content: Any) -> None:
        rt.store.set(
            "loan", loan_id, attribute, content, source=ENTERED, collected_by=by, change_reason="booking classification"
        )

    for name in ("gl_account_map", "call_report_category", "cecl_segment"):
        if classification.get(name) not in (None, "", {}):
            put(name, classification[name])
    # AR-19: a loan that is HVCRE has the parameter risk weight. Otherwise the caller gives the value.
    weight: Any = classification.get("risk_weight")
    if determinations.effective_outcome(rt.conn, "AR-19", credit_request_id) == HVCRE:
        weight = hvcre_weight
    if weight not in (None, ""):
        put("risk_weight", Decimal(str(weight)))
    # Copy only fully supported boolean flags from the actual current classification.
    current = determinations.current(rt.conn, "AR-14", credit_request_id)
    if (
        current is not None
        and current.outcome in ("ybs", "not_ybs")
        and current.details.get("scope_status") == "included"
        and all(type(current.details.get(flag)) is bool for flag in ("young", "beginning", "small"))
    ):
        for flag in ("young", "beginning", "small"):
            put(f"ybs_{flag}", current.details[flag])


def _snapshot_determinations(rt: Runtime, subjects: list[str]) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    for subject in dict.fromkeys(subjects):
        rows = rt.conn.execute(
            "SELECT DISTINCT rule_id FROM determination WHERE subject_id = ? AND superseded_at IS NULL"
            " ORDER BY rule_id",
            (subject,),
        ).fetchall()
        for row in rows:
            item = determinations.current(rt.conn, row["rule_id"], subject)
            if item is None:
                continue
            found.append(
                {
                    "determination_id": item.determination_id,
                    "rule_id": item.rule_id,
                    "rule_version": item.rule_version,
                    "subject_id": item.subject_id,
                    "outcome": item.outcome,
                    "effective_outcome": determinations.effective_outcome(rt.conn, item.rule_id, subject),
                    "details": item.details,
                    "facts_read": item.facts_read,
                    "params_read": item.params_read,
                    "outcomes_read": item.outcomes_read,
                    "evaluated_at": item.evaluated_at,
                }
            )
    return found


def _snapshot_content(rt: Runtime, loan_id: str) -> dict[str, Any]:
    credit_request_id, application_id = _application_of_loan(rt, loan_id)
    subjects = [application_id]
    requests = request_ids(rt, application_id)
    fact_versions: dict[str, dict[str, dict[str, int]]] = {}

    def snapshot_facts(entity: str, entity_id: str) -> dict[str, Any]:
        facts = rt.store.current(entity, entity_id)
        fact_versions.setdefault(entity, {})[entity_id] = {name: fact.fact_id for name, fact in facts.items()}
        return {name: fact.value for name, fact in facts.items()}

    content: dict[str, Any] = {
        "loan_id": loan_id,
        "application_id": application_id,
        "credit_request_id": credit_request_id,
        "application": snapshot_facts("application", application_id),
        "fact_versions": fact_versions,
        "parties": [],
        "credit_requests": [],
        "collateral": [],
        "valuations_relied_on": [],
        "ratings": [],
        "pricing": [],
        "terms": {},
        # the shape that the reports read (specification section 7, content shape of the snapshot)
        "term_sets": {stage: current_terms(rt, credit_request_id, stage) for stage in STAGES},
    }
    for row in rt.conn.execute(
        "SELECT id, party_id FROM application_party WHERE application_id = ? ORDER BY rowid", (application_id,)
    ).fetchall():
        content["parties"].append(
            {
                "application_party": snapshot_facts("application_party", row["id"]) | {"id": row["id"]},
                "party": snapshot_facts("party", row["party_id"]) | {"id": row["party_id"]},
            }
        )
    for request_id in requests:
        subjects.append(request_id)
        content["credit_requests"].append({"id": request_id, "facts": snapshot_facts("credit_request", request_id)})
        for pricing in rt.conn.execute(
            "SELECT id FROM pricing_terms WHERE credit_request_id = ? ORDER BY rowid", (request_id,)
        ).fetchall():
            from los.services.pricing import assess_current_eir

            assessment = assess_current_eir(rt, request_id)
            facts = snapshot_facts("pricing_terms", pricing["id"])
            item = {"id": pricing["id"], "credit_request_id": request_id, "facts": facts}
            if assessment.group.status != "not_grouped":
                selected = pricing["id"] == assessment.terms_id
                facts["eir"] = assessment.eir if selected else None
                item["eir_status"] = assessment.status if selected else "not_available"
                item["eir_fingerprint"] = assessment.fingerprint if selected else None
                item["eir_group_id"] = assessment.group.group_id
                item["eir_shared_costs"] = [
                    {
                        "cost_id": share.cost_id,
                        "kind": share.kind,
                        "amount": share.amount,
                        "policy_version_id": share.policy_version_id,
                        "source_reference": share.source_reference,
                    }
                    for share in (*assessment.shared_stock, *assessment.shared_origination)
                ]
            content["pricing"].append(item)
        content["terms"][request_id] = {stage: current_terms(rt, request_id, stage) for stage in STAGES}
        for link in links_of(rt, request_id):
            subjects.extend([link["id"], link["collateral_id"]])
            content["collateral"].append(
                {
                    "link_id": link["id"],
                    "link": snapshot_facts("collateral_link", link["id"]),
                    "collateral_id": link["collateral_id"],
                    "collateral": snapshot_facts("collateral", link["collateral_id"]),
                }
            )
            for valuation in rt.conn.execute(
                "SELECT id FROM valuation WHERE collateral_id = ? ORDER BY rowid", (link["collateral_id"],)
            ).fetchall():
                if fact_value(rt, "valuation", valuation["id"], "relied_on_for_decision") is True:
                    content["valuations_relied_on"].append(
                        {"id": valuation["id"], "facts": snapshot_facts("valuation", valuation["id"])}
                    )
    for decision in rt.conn.execute(
        "SELECT id FROM credit_decision WHERE application_id = ? ORDER BY rowid", (application_id,)
    ).fetchall():
        facts = snapshot_facts("credit_decision", decision["id"])
        content["ratings"].append({"decision_id": decision["id"], "risk_rating": facts.get("risk_rating")})
    content["determinations"] = _snapshot_determinations(rt, subjects)
    content["loan"] = snapshot_facts("loan", loan_id)
    return json.loads(json.dumps(content, sort_keys=True, default=_json_text))


def _json_text(value: Any) -> str:
    if isinstance(value, Decimal):
        return format(value, "f")
    return value.isoformat() if isinstance(value, (date, datetime)) else str(value)


@implements("103", "197")
def write_snapshot(rt: Runtime, loan_id: str, *, by: str) -> None:
    """Write the origination snapshot of a loan. It is written once. The database refuses a change."""
    content = _snapshot_content(rt, loan_id)
    rt.conn.execute(
        "INSERT INTO origination_snapshot (loan_id, written_at, written_by, content) VALUES (?, ?, ?, ?)",
        (loan_id, rt.clock.now().isoformat(), by, json.dumps(content, sort_keys=True)),
    )


@implements("IC-3", "G-07", "202")
def book(
    rt: Runtime,
    loan_id: str,
    booked_terms: dict[str, Any],
    classification: Mapping[str, Any],
    *,
    by: str,
) -> None:
    """Book a loan. Record the booked terms and the classification, run G-07, write the snapshot and EV-18.

    The application moves to `booked` when all its loans are booked. Nothing is kept when G-07 blocks.
    """
    _require_user(by)
    credit_request_id, application_id = _application_of_loan(rt, loan_id)
    status = status_of(rt, application_id)
    if status != "funded":
        raise WorkflowError(f"The application is '{status}'. Booking needs 'funded'.")
    if fact_value(rt, "loan", loan_id, "booked_at") is not None:
        raise WorkflowError(f"The loan '{loan_id}' is booked already.")
    now = rt.clock.now()
    hvcre_weight = (
        _hvcre_booking_weight(rt, loan_id, application_id)
        if determinations.effective_outcome(rt.conn, "AR-19", credit_request_id) == HVCRE
        else None
    )
    with transaction(rt.conn):
        record_terms(rt, credit_request_id, "booked", booked_terms, by=by)
        current_ybs = determinations.current(rt.conn, "AR-14", credit_request_id)
        if current_ybs is not None and current_ybs.subject_entity == "credit_request":
            from los.rules.engine import run_rules

            run_rules(rt, application_id, by=by, only=("AR-14", credit_request_id))
        _set_classification(rt, loan_id, credit_request_id, classification, by, hvcre_weight=hvcre_weight)
        _refuse("G-07", check(rt, "G-07", application_id, loan_id=loan_id))
        rt.store.set("loan", loan_id, "booked_at", now, source=SOURCE, collected_by=by)
        write_snapshot(rt, loan_id, by=by)
        record_event(
            rt,
            application_id,
            BOOKING_EVENT,
            by=by,
            occurred_at=now,
            payload={"loan_id": loan_id, "credit_request_id": credit_request_id},
        )
        rows = rt.conn.execute(
            "SELECT l.id FROM loan l JOIN credit_request c ON c.id = l.credit_request_id WHERE c.application_id = ?",
            (application_id,),
        ).fetchall()
        if all(fact_value(rt, "loan", row["id"], "booked_at") is not None for row in rows):
            transition(rt, application_id, "booked", by=by, reason="all loans booked")

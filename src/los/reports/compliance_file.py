"""The compliance file of one application: each regime with its proof (step e03 of plan role-pilot).

An examiner chooses a loan and asks for the proof: which rules applied and why, which notices went out and when,
and who decided. The product holds each record. This module collects them in five parts: the head, the regimes,
the decision, the people and the monitoring information.

The module writes nothing. It never reads a value of the monitoring information (MI-2): it says only that the
information was requested and recorded, and it counts the rows of the access log.
"""

from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from los import monitoring
from los.controls import who_entered
from los.deadlines.engine import deadlines_of, load_rules
from los.notices.send import load_notices
from los.reports import regimes
from los.rules import determinations
from los.rules.base import RULES
from los.rules.engine import subjects
from los.runtime import Runtime
from los.spec import implements
from los.workflow.events import events_of
from los.workflow.states import status_of

# The regimes in whose part a sent notice shows. A notice that is not in the list shows under "other notices".
NOTICE_REGIMES = {
    "N-01": ("ecoa", "fcra", "fca_borrower_rights"),
    "N-02": ("ecoa",),
    "N-03": ("ecoa", "hpml"),
    "N-04": ("fca_borrower_rights",),
    "N-05": ("fca_borrower_rights",),
    "N-06": ("flood",),
    "N-07": ("flood",),
    "N-08-LE": ("reg_z_trid",),
    "N-08-CD": ("reg_z_trid",),
    "N-09": ("fca_borrower_rights",),
    "N-10": ("ecoa", "hmda"),
    "N-11": ("territory",),
    "N-12": ("fcra",),
    "N-13": ("fcra",),
}
MAIN_EVENTS = (
    ("EV-01", "Application received"),
    ("EV-04", "Application complete"),
    ("EV-05", "Loan Estimate sent"),
    ("EV-06", "Intent to proceed received"),
    ("EV-10", "Credit decision made"),
    ("EV-11", "Notice of action delivered"),
    ("EV-12", "Application withdrawn"),
    ("EV-14", "Closing Disclosure received"),
    ("EV-16", "Consummation"),
    ("EV-17", "Funds disbursed"),
    ("EV-18", "Loan booked"),
)
AMOUNTS = ("requested_amount", "approved_amount", "commitment_amount", "note_amount")
DECISION_FACTS = (
    "decision",
    "decided_at",
    "decided_by",
    "authority_basis",
    "risk_rating",
    "underwriting_standard_results",
    "exceptions",
    "adverse_reasons",
    "counteroffer_terms",
    "counteroffer_expires_at",
    "reasons_reviewed_by",
    "credit_narrative",
    "decision_basis",
)
# A decision with no recorded basis is the decision of a person.
BY_A_PERSON = "judgmental"
MONITORING_NOTICE = "N-10"


def _ids(rt: Runtime, sql: str, *args: str) -> list[str]:
    return [row[0] for row in rt.conn.execute(sql, args).fetchall()]


def _facts(rt: Runtime, entity: str, entity_id: str) -> dict[str, Any]:
    return {name: fact.value for name, fact in rt.store.current(entity, entity_id).items()}


def _user(rt: Runtime, user_id: str | None) -> dict[str, str] | None:
    if not user_id:
        return None
    row = rt.conn.execute("SELECT display_name FROM app_user WHERE user_id = ?", (user_id,)).fetchone()
    return {"user_id": user_id, "display_name": row["display_name"] if row else user_id}


def _users(rt: Runtime, user_ids: Any) -> list[dict[str, str]]:
    found = [_user(rt, user_id) for user_id in dict.fromkeys(user_ids or ())]
    return sorted((item for item in found if item), key=lambda item: item["display_name"])


def _party_name(rt: Runtime, party_id: str | None) -> str | None:
    return _facts(rt, "party", party_id).get("legal_name") if party_id else None


# ------------------------------------------------------------------------------------------------------ the head


def _head(rt: Runtime, application_id: str) -> dict[str, Any]:
    facts = _facts(rt, "application", application_id)
    parties: dict[str, dict[str, Any]] = {}
    links = rt.conn.execute(
        "SELECT id, party_id FROM application_party WHERE application_id = ? ORDER BY rowid", (application_id,)
    ).fetchall()
    for link in links:
        item = parties.setdefault(
            link["party_id"], {"party_id": link["party_id"], "name": _party_name(rt, link["party_id"]), "roles": []}
        )
        role = _facts(rt, "application_party", link["id"]).get("role")
        if role and role not in item["roles"]:
            item["roles"].append(role)
    requests = []
    for request_id in _ids(rt, "SELECT id FROM credit_request WHERE application_id = ? ORDER BY rowid", application_id):
        request = _facts(rt, "credit_request", request_id)
        sql = "SELECT id FROM purpose_allocation WHERE credit_request_id = ? ORDER BY rowid"
        purposes = [_facts(rt, "purpose_allocation", item) for item in _ids(rt, sql, request_id)]
        requests.append(
            {
                "credit_request_id": request_id,
                "product_id": request.get("product_id"),
                **{name: request.get(name) for name in AMOUNTS},
                "purposes": [
                    {name: purpose.get(name) for name in ("use_of_proceeds", "purpose_class", "amount")}
                    for purpose in purposes
                ],
            }
        )
    main_events = []
    for event_type, label in MAIN_EVENTS:
        found = events_of(rt, application_id, event_type)
        if found:
            main_events.append({"event_type": event_type, "label": label, "occurred_at": found[0].occurred_at})
    return {
        "application_id": application_id,
        "application_number": facts.get("application_number"),
        "status": status_of(rt, application_id),
        "assigned_officer": _user(rt, facts.get("assigned_officer_user_id")),
        "parties": list(parties.values()),
        "credit_requests": requests,
        "main_events": main_events,
    }


# ---------------------------------------------------------------------------------------------------- the regimes


def _subject_ref(rt: Runtime, entity: str, entity_id: str) -> str:
    """A reference for `names.resolve`. A collateral link shows as its collateral."""
    if entity == "collateral_link":
        row = rt.conn.execute("SELECT collateral_id FROM collateral_link WHERE id = ?", (entity_id,)).fetchone()
        return f"collateral:{row['collateral_id']}" if row else f"collateral:{entity_id}"
    return f"{entity}:{entity_id}"


def _determinations(
    rt: Runtime, application_id: str, regime: regimes.Regime, recorded: dict | None = None
) -> tuple[list[dict], list[dict]]:
    """The current determinations of the rules of a regime, and each override of a determination of these rules."""
    found: list[dict] = []
    overrides: list[dict] = []
    for rule_id in regime.rules:
        if rule_id not in RULES:
            continue  # The audit records the unknown configured ID separately.
        entity = RULES[rule_id].subject
        for subject_id in subjects(rt, application_id, entity):
            subject_ref = _subject_ref(rt, entity, subject_id)
            current = determinations.current(rt.conn, rule_id, subject_id)
            if recorded is not None:
                recorded[(rule_id, subject_id)] = current
            if current is not None:
                found.append(
                    {
                        "determination_id": current.determination_id,
                        "rule_id": rule_id,
                        "subject_ref": subject_ref,
                        "outcome": current.outcome,
                        "effective_outcome": determinations.effective_outcome(rt.conn, rule_id, subject_id),
                        "rationale": current.rationale,
                        "missing_facts": list(current.missing_facts),
                        "citations": list(current.cites),
                        "evaluated_at": current.evaluated_at,
                    }
                )
            rows = rt.conn.execute(
                "SELECT o.*, d.outcome AS original_outcome, r.refused_by, r.refused_at, "
                "r.reason AS refusal_reason FROM determination_override o"
                " JOIN determination d USING (determination_id) "
                "LEFT JOIN determination_override_refusal r ON r.override_id = o.override_id "
                "WHERE d.rule_id = ? AND d.subject_id = ?"
                " ORDER BY o.override_id",
                (rule_id, subject_id),
            ).fetchall()
            overrides.extend(
                {
                    "override_id": row["override_id"],
                    "determination_id": row["determination_id"],
                    "rule_id": rule_id,
                    "subject_ref": subject_ref,
                    "original_outcome": row["original_outcome"],
                    "outcome": row["outcome"],
                    "reason": row["reason"],
                    "requested_by": _user(rt, row["requested_by"]),
                    "requested_at": row["requested_at"],
                    "approved_by": _user(rt, row["approved_by"]),
                    "authority": row["authority"],
                    "approved_at": row["approved_at"],
                    "status": "approved" if row["approved_by"] else "refused" if row["refused_by"] else "pending",
                    "refused_by": _user(rt, row["refused_by"]),
                    "refused_at": row["refused_at"],
                    "refusal_reason": row["refusal_reason"],
                }
                for row in rows
            )
    return found, overrides


def _event_label(definitions: dict[str, str], event_type: str) -> str:
    """Words for an event type: its short name, its definition, or the words of its code."""
    short = dict(MAIN_EVENTS).get(event_type) or definitions.get(event_type)
    if short:
        return short
    kind, _, notice_id = event_type.partition(":")
    words = kind.replace("_", " ").capitalize()
    return f"{words} ({notice_id})" if notice_id else words


@implements("247")
def _deadlines(rt: Runtime, application_id: str, regime: regimes.Regime) -> list[dict]:
    """The legal deadlines of a regime, with the event that met each one."""
    rules = {rule.spec_id: rule for rule in load_rules(rt.reference_dir)}
    events = {event.event_id: event for event in events_of(rt, application_id)}
    definitions = dict(rt.conn.execute("SELECT event_type, definition FROM event_type").fetchall())
    found = []
    requests = set(subjects(rt, application_id, "credit_request"))
    parties = set(_ids(rt, "SELECT party_id FROM application_party WHERE application_id = ?", application_id))
    for item in deadlines_of(rt, application_id):
        if item.cls != regimes.LEGAL or item.deadline_rule_id.split(" ")[0] not in regime.deadlines:
            continue
        rule = rules.get(item.deadline_rule_id)
        met = events.get(item.satisfied_by_event_id)
        trigger = events.get(item.trigger_event_id)
        candidates = [
            entity
            for entity, matches in (
                ("application", item.subject_id == application_id),
                ("credit_request", item.subject_id in requests),
                ("party", item.subject_id in parties),
            )
            if matches
        ]
        entity = candidates[0] if len(candidates) == 1 else None
        row = {
            "deadline_rule_id": item.deadline_rule_id,
            "title": rule.title if rule else item.deadline_rule_id,
            "citation": rule.cite if rule and rule.cite else regime.citation,
            "due_at": item.due_at,
            "status": item.status,
            "subject_id": item.subject_id,
            "subject_ref": _subject_ref(rt, entity, item.subject_id) if entity else None,
            "note": item.note,
            "trigger": None
            if trigger is None
            else {
                "event_id": trigger.event_id,
                "event_type": trigger.event_type,
                "occurred_at": trigger.occurred_at,
            },
            "met_by": None
            if met is None
            else {
                "event_type": met.event_type,
                "label": _event_label(definitions, met.event_type),
                "occurred_at": met.occurred_at,
                "recorded_by": _user(rt, met.recorded_by),
            },
        }
        if item.deadline_rule_id == "DL-41":
            opened = events.get(item.trigger_event_id)
            if opened is not None and opened.event_type == "mla_disclosure_duty_opened_draft":
                request = opened.payload.get("credit_request_id")
                recipient = opened.payload.get("party_id")
                if isinstance(request, str) and isinstance(recipient, str) and recipient == item.subject_id:
                    exact_stop = (
                        met is not None
                        and met.payload.get("credit_request_id") == request
                        and met.payload.get("party_id") == recipient
                    )
                    row["mla_scope"] = {
                        "credit_request_id": request,
                        "recipient_party_id": recipient,
                        "recipient": _party_name(rt, recipient),
                        "satisfaction_event_id": met.event_id if exact_stop else None,
                    }
        found.append(row)
    return found


def _sent_notices(rt: Runtime, application_id: str) -> list[dict]:
    templates = load_notices(rt)
    rows = rt.conn.execute(
        "SELECT communication_id, template_id, recipient_party_id, is_copy, method, sent_at FROM communication"
        " WHERE application_id = ? ORDER BY sent_at, rowid",
        (application_id,),
    ).fetchall()
    return [
        {
            "communication_id": row["communication_id"],
            "notice_id": row["template_id"],
            "title": templates.get(row["template_id"], {}).get("title", row["template_id"]),
            "recipient": _party_name(rt, row["recipient_party_id"]),
            "is_copy": bool(row["is_copy"]),
            "method": row["method"],
            "sent_at": row["sent_at"],
        }
        for row in rows
    ]


def _regimes(
    rt: Runtime,
    application_id: str,
    sent: list[dict],
    known: list[regimes.Regime],
    recorded: dict,
    *,
    statuses: list[regimes.RegimeStatus] | None = None,
) -> list[dict]:
    if statuses is None:
        statuses = regimes.regime_statuses(rt, application_id, known)
    parts = []
    for regime, status in zip(known, statuses, strict=True):
        found, overrides = _determinations(rt, application_id, regime, recorded)
        parts.append(
            {
                "regime_id": regime.regime_id,
                "label": regime.label,
                "regulator": regime.regulator,
                "citation": regime.citation,
                "mark": status.mark,
                "reasons": [
                    {**asdict(reason), "subject_ref": _subject_ref(rt, reason.subject_entity, reason.subject_id)}
                    for reason in status.reasons
                ],
                "determinations": found,
                "overrides": overrides,
                "deadlines": _deadlines(rt, application_id, regime),
                "notices": [item for item in sent if regime.regime_id in NOTICE_REGIMES.get(item["notice_id"], ())],
            }
        )
        if regime.regime_id == "fca_borrower_rights":
            from los.deadlines.rdd_rights import assess

            parts[-1]["rate_review"] = assess(rt, application_id)
    return parts


def _recorded_time(value: str) -> datetime:
    instant = datetime.fromisoformat(value)
    if instant.tzinfo is None or instant.utcoffset() is None:
        raise ValueError("A recorded time has no time zone.")
    return instant


def _spread_audit(rt: Runtime, application_id: str, recorded: dict) -> tuple[list[dict], list[dict]]:
    """Compare only retained outputs that name the same request and exact source fact."""
    comparisons, not_run = [], []
    for request in subjects(rt, application_id, "credit_request"):
        determination = recorded.get(("AR-05", request))
        if determination is None:
            not_run.append(
                {
                    "check": "hpml_source_rate_spread",
                    "credit_request_id": request,
                    "reason": "AR-05 has no current determination.",
                }
            )
            not_run.append(
                {
                    "check": "hpml_hmda_rate_spread",
                    "credit_request_id": request,
                    "reason": "AR-05 has no current determination.",
                }
            )
            continue
        refs = [
            (key, value)
            for key, value in determination.facts_read.items()
            if key.startswith("pricing_terms:") and key.endswith(":rate_spread")
        ]
        if len(refs) != 1:
            not_run.append(
                {
                    "check": "hpml_source_rate_spread",
                    "credit_request_id": request,
                    "reason": "AR-05 does not identify one rate-spread fact version.",
                }
            )
            not_run.append(
                {
                    "check": "hpml_hmda_rate_spread",
                    "credit_request_id": request,
                    "reason": "AR-05 does not identify one rate-spread fact version.",
                }
            )
            continue
        fact_key, fact_id = refs[0]
        row = rt.conn.execute(
            "SELECT f.fact_id, f.value, f.source, f.collected_at, f.supporting_document_id, f.entity_id "
            "FROM fact f JOIN pricing_terms p ON p.id=f.entity_id "
            "WHERE f.fact_id=? AND f.entity='pricing_terms' AND f.attribute='rate_spread' "
            "AND p.credit_request_id=?",
            (fact_id, request),
        ).fetchone()
        hpml_value = determination.details.get("rate_spread")
        try:
            source_value = (
                Decimal(row["value"]) if row and fact_key == f"pricing_terms:{row['entity_id']}:rate_spread" else None
            )
            spread = Decimal(hpml_value) if isinstance(hpml_value, str) and hpml_value else None
            if (
                source_value is None
                or spread is None
                or not source_value.is_finite()
                or not spread.is_finite()
                or _recorded_time(row["collected_at"]) > _recorded_time(determination.evaluated_at)
            ):
                raise ValueError
        except (InvalidOperation, TypeError, ValueError):
            for check in ("hpml_source_rate_spread", "hpml_hmda_rate_spread"):
                not_run.append(
                    {
                        "check": check,
                        "credit_request_id": request,
                        "reason": "The scoped fact version or recorded spread is unavailable.",
                    }
                )
            continue
        source = {
            "value": row["value"],
            "fact_id": row["fact_id"],
            "fact_key": fact_key,
            "source": row["source"],
            "recorded_at": row["collected_at"],
            "supporting_document_id": row["supporting_document_id"],
        }
        hpml = {
            "value": hpml_value,
            "determination_id": determination.determination_id,
            "recorded_at": determination.evaluated_at,
        }
        comparisons.append(
            {
                "check": "hpml_source_rate_spread",
                "credit_request_id": request,
                "status": "matched" if spread == source_value else "conflict",
                "fact_id": row["fact_id"],
                "source": source,
                "hpml": hpml,
            }
        )
        rows = rt.conn.execute(
            "SELECT r.quarter, r.row, r.built_at, l.locked_at, x.sources FROM hmda_register_row r "
            "JOIN hmda_quarter_lock l ON l.quarter=r.quarter "
            "LEFT JOIN hmda_register_lineage x ON x.credit_request_id=r.credit_request_id AND x.quarter=r.quarter "
            "WHERE r.application_id=? AND r.credit_request_id=? ORDER BY r.quarter",
            (application_id, request),
        ).fetchall()
        if not rows:
            not_run.append(
                {
                    "check": "hpml_hmda_rate_spread",
                    "credit_request_id": request,
                    "reason": "No locked HMDA register row exists for this credit request.",
                }
            )
        for entry in rows:
            try:
                captured = json.loads(entry["row"])
                sources = json.loads(entry["sources"])
                refs = [str(item["id"]) for item in sources["rate_spread"] if item.get("kind") == "fact"]
                if (
                    len(refs) != 1
                    or refs[0] != str(row["fact_id"])
                    or captured.get("hpml") is not True
                    or _recorded_time(row["collected_at"]) > _recorded_time(entry["built_at"])
                    or _recorded_time(entry["built_at"]) > _recorded_time(entry["locked_at"])
                ):
                    raise ValueError
                value = captured["rate_spread"]
                if not isinstance(value, str):
                    raise ValueError
                recorded = Decimal(value)
                if not recorded.is_finite():
                    raise ValueError
            except (KeyError, TypeError, ValueError, InvalidOperation, AttributeError):
                not_run.append(
                    {
                        "check": "hpml_hmda_rate_spread",
                        "credit_request_id": request,
                        "quarter": entry["quarter"],
                        "reason": "The locked spread and its exact source version are not comparable.",
                    }
                )
                continue
            hmda = {
                "value": str(value),
                "quarter": entry["quarter"],
                "recorded_at": entry["built_at"],
                "locked_at": entry["locked_at"],
            }
            comparisons.append(
                {
                    "check": "hpml_hmda_rate_spread",
                    "credit_request_id": request,
                    "status": "matched" if spread == recorded else "conflict",
                    "fact_id": row["fact_id"],
                    "source": source,
                    "hpml": hpml,
                    "hmda": hmda,
                }
            )
    return comparisons, not_run


def _consummation_audit(rt: Runtime, application_id: str) -> tuple[list[dict], list[dict]]:
    """Compare a scoped EV-16 instant with its unique request loan fact."""
    comparisons, not_run = [], []
    events = events_of(rt, application_id, "EV-16")
    for request in subjects(rt, application_id, "credit_request"):
        scoped = [
            event
            for event in events
            if isinstance(event.payload.get("tolerance_results"), dict)
            and request in event.payload["tolerance_results"]
            and event.payload.get("credit_request_id", request) == request
        ]
        loans = _ids(rt, "SELECT id FROM loan WHERE credit_request_id = ? ORDER BY rowid", request)
        if len(scoped) != 1 or len(loans) != 1:
            not_run.append(
                {
                    "check": "consummation_event_loan_time",
                    "credit_request_id": request,
                    "reason": "One consummation event scoped to the credit request and one loan are required.",
                }
            )
            continue
        event = scoped[0]
        try:
            fact = rt.store.get("loan", loans[0], "consummated_at")
        except (ValueError, TypeError, OverflowError):
            fact = None
        if (
            fact is None
            or not isinstance(fact.value, datetime)
            or fact.value.tzinfo is None
            or fact.value.utcoffset() is None
            or event.occurred_at.tzinfo is None
            or event.occurred_at.utcoffset() is None
        ):
            not_run.append(
                {
                    "check": "consummation_event_loan_time",
                    "credit_request_id": request,
                    "reason": "The consummation instant is missing or has no time zone.",
                }
            )
            continue
        comparisons.append(
            {
                "check": "consummation_event_loan_time",
                "credit_request_id": request,
                "status": "matched" if event.occurred_at == fact.value else "conflict",
                "event": {
                    "event_id": event.event_id,
                    "value": event.occurred_at.isoformat(),
                    "recorded_at": event.recorded_at.isoformat(),
                },
                "loan": {
                    "loan_id": loans[0],
                    "fact_id": fact.fact_id,
                    "value": fact.value.isoformat(),
                    "source": fact.source,
                    "recorded_at": fact.collected_at,
                    "supporting_document_id": fact.supporting_document_id,
                },
            }
        )
    return comparisons, not_run


def _audit(rt: Runtime, application_id: str, parts: list[dict], known: list[regimes.Regime], recorded: dict) -> dict:
    comparisons, not_run = _spread_audit(rt, application_id, recorded)
    event_comparisons, event_not_run = _consummation_audit(rt, application_id)
    comparisons.extend(event_comparisons)
    not_run.extend(event_not_run)
    missing = []
    exempt_atr = {
        subject
        for (rule, subject), item in recorded.items()
        if rule == "AR-03" and item is not None and item.outcome == "exempt_business_or_agricultural_purpose"
    }
    scoped_subjects = {
        entity: subjects(rt, application_id, entity)
        for entity in {RULES[rule_id].subject for regime in known for rule_id in regime.rules if rule_id in RULES}
    }
    requests = scoped_subjects.get("credit_request", [])
    for part in parts:
        for determination in part["determinations"]:
            if determination["missing_facts"]:
                missing.append(
                    {
                        "regime_id": part["regime_id"],
                        "rule_id": determination["rule_id"],
                        "subject_ref": determination["subject_ref"],
                        "determination_id": determination["determination_id"],
                        "missing_facts": determination["missing_facts"],
                    }
                )
    for regime in known:
        for rule_id in regime.rules:
            if rule_id not in RULES:
                not_run.append(
                    {
                        "check": "regime_rule",
                        "regime_id": regime.regime_id,
                        "rule_id": rule_id,
                        "reason": "The rule ID is not registered.",
                    }
                )
                continue
            entity = RULES[rule_id].subject
            current_subjects = scoped_subjects[entity]
            if not current_subjects:
                if entity == "collateral_link" and requests:
                    continue  # Existing regime policy treats unsecured credit as having no link subject.
                not_run.append(
                    {
                        "check": "regime_rule",
                        "regime_id": regime.regime_id,
                        "rule_id": rule_id,
                        "reason": f"No {entity.replace('_', ' ')} subject is recorded.",
                    }
                )
                continue
            for subject in current_subjects:
                if rule_id == "AR-22" and subject in exempt_atr:
                    continue
                if recorded.get((rule_id, subject)) is None:
                    not_run.append(
                        {
                            "check": "regime_rule",
                            "regime_id": regime.regime_id,
                            "rule_id": rule_id,
                            "subject_ref": _subject_ref(rt, entity, subject),
                            "reason": "No current determination was recorded.",
                        }
                    )
    return {
        "policy": "Institution evidence consistency review. Review each conflict to determine its cause.",
        "comparisons": comparisons,
        "missing_evidence": missing,
        "not_run": not_run,
    }


# --------------------------------------------------------------------------------------------------- the decision


def _delegation(rt: Runtime, delegation_id: str | None) -> dict[str, Any] | None:
    if not delegation_id:
        return None
    row = rt.conn.execute("SELECT * FROM delegation WHERE delegation_id = ?", (delegation_id,)).fetchone()
    return {
        "delegation_id": delegation_id,
        "role": row["role"] if row else None,
        "max_exposure": row["max_exposure"] if row else None,
        "weakest_risk_rating": row["weakest_risk_rating"] if row else None,
    }


def _decisions(rt: Runtime, application_id: str) -> list[dict]:
    """Each credit decision of the application, oldest first."""
    sql = "SELECT id FROM credit_decision WHERE application_id = ? ORDER BY created_at, rowid"
    found = []
    for decision_id in _ids(rt, sql, application_id):
        facts = _facts(rt, "credit_decision", decision_id)
        value = {name: facts.get(name) for name in DECISION_FACTS}
        if value["decision"] is None:
            continue
        found.append(
            {
                "decision_id": decision_id,
                "decision": value["decision"],
                "decided_at": value["decided_at"],
                "decided_by": _users(rt, value["decided_by"]),
                "basis": value["decision_basis"] or BY_A_PERSON,
                "delegation": _delegation(rt, value["authority_basis"]),
                "risk_rating": value["risk_rating"],
                "standards": value["underwriting_standard_results"] or [],
                "exceptions": value["exceptions"] or [],
                "reasons": value["adverse_reasons"] or [],
                "reasons_reviewed_by": _users(rt, value["reasons_reviewed_by"]),
                "counteroffer_terms": value["counteroffer_terms"],
                "counteroffer_expires_at": value["counteroffer_expires_at"],
                "credit_narrative": value["credit_narrative"] or None,
            }
        )
    return found


def _exceptions_on_file(rt: Runtime, application_id: str) -> list[dict]:
    """Each exception of the underwriting record. A denial does not copy them to the decision."""
    sql = "SELECT id FROM underwriting_exception WHERE application_id = ? ORDER BY rowid"
    found = []
    for exception_id in _ids(rt, sql, application_id):
        facts = _facts(rt, "underwriting_exception", exception_id)
        if "standard" in facts:
            found.append({name: facts.get(name) for name in ("standard", "compensating_factors")})
    return found


def _compensating_controls(rt: Runtime, application_id: str) -> list[dict]:
    rows = rt.conn.execute(
        "SELECT duty_pair, reason, approved_by, approved_at FROM compensating_control WHERE application_id = ?"
        " ORDER BY approved_at, rowid",
        (application_id,),
    ).fetchall()
    return [
        {
            "duty_pair": row["duty_pair"],
            "reason": row["reason"],
            "approved_by": _user(rt, row["approved_by"]),
            "approved_at": row["approved_at"],
        }
        for row in rows
    ]


# ----------------------------------------------------------------------------------------------------- the people


def _people(rt: Runtime, application_id: str, decisions: list[dict]) -> dict[str, list[dict]]:
    statements = _ids(
        rt,
        "SELECT id FROM financial_statement WHERE party_id IN"
        " (SELECT party_id FROM application_party WHERE application_id = ?)",
        application_id,
    )
    lines = [
        line
        for statement_id in statements
        for line in _ids(rt, "SELECT id FROM income_line WHERE financial_statement_id = ?", statement_id)
    ]
    entered = who_entered(rt, "financial_statement", statements) | who_entered(rt, "income_line", lines)
    valuations = _ids(
        rt,
        "SELECT id FROM valuation WHERE collateral_id IN (SELECT collateral_id FROM collateral_link WHERE"
        " credit_request_id IN (SELECT id FROM credit_request WHERE application_id = ?))",
        application_id,
    )
    # The user who orders a valuation collects its first fact.
    ordered = []
    for valuation_id in valuations:
        row = rt.conn.execute(
            "SELECT collected_by FROM fact WHERE entity = 'valuation' AND entity_id = ? ORDER BY fact_id LIMIT 1",
            (valuation_id,),
        ).fetchone()
        if row:
            ordered.append(row["collected_by"])
    disbursements = _ids(
        rt,
        "SELECT d.id FROM disbursement d JOIN loan l ON l.id = d.loan_id"
        " JOIN credit_request c ON c.id = l.credit_request_id WHERE c.application_id = ? ORDER BY d.rowid",
        application_id,
    )
    funds = [_facts(rt, "disbursement", item) for item in disbursements]
    return {
        "entered_financial_facts": _users(rt, entered),
        "ordered_valuation": _users(rt, ordered),
        "decided": _users(rt, [user["user_id"] for item in decisions for user in item["decided_by"]]),
        "authorized_funds": _users(rt, [item["authorized_by"] for item in funds if item.get("authorized_by")]),
        "released_funds": _users(rt, [item["released_by"] for item in funds if item.get("released_by")]),
    }


# ----------------------------------------------------------------------------------- the monitoring information


def _monitoring(rt: Runtime, application_id: str, sent: list[dict]) -> dict[str, Any]:
    """Facts about the collection only. This function reads no value of the monitoring information."""
    notices = [item for item in sent if item["notice_id"] == MONITORING_NOTICE]
    # Only the key columns of the restricted table: which parties have a record.
    recorded = _ids(rt, "SELECT party_id FROM monitoring_information WHERE application_id = ?", application_id)
    log = monitoring.access_log_of(rt, application_id)
    return {
        "required": monitoring.should_request(rt, application_id).requested,
        "requested_at": notices[0]["sent_at"] if notices else None,
        "recorded": bool(recorded),
        "recorded_parties": len(recorded),
        "access_log_count": len(log),
        "refused_count": sum(1 for row in log if not row.allowed),
    }


def compliance_file(rt: Runtime, application_id: str, *, include_suite_directory: bool = False) -> dict[str, Any]:
    """The five parts of the compliance file of one application, in the order that an examiner reads them."""
    sent = _sent_notices(rt, application_id)
    decisions = _decisions(rt, application_id)
    known = regimes.load_regimes(rt.reference_dir)
    statuses = regimes.regime_statuses(rt, application_id, known)
    recorded = {}
    parts = _regimes(rt, application_id, sent, known, recorded, statuses=statuses)
    head = _head(rt, application_id)
    head["audit"] = _audit(rt, application_id, parts, known, recorded)
    result = {
        "head": head,
        "regimes": parts,
        "other_notices": [item for item in sent if item["notice_id"] not in NOTICE_REGIMES],
        "decision": {
            "items": decisions,
            "exceptions_on_file": _exceptions_on_file(rt, application_id),
            "compensating_controls": _compensating_controls(rt, application_id),
        },
        "people": _people(rt, application_id, decisions),
        "monitoring_information": _monitoring(rt, application_id, sent),
    }
    if include_suite_directory:
        result["suite_directory"] = regimes.suite_directory(rt, application_id, known, statuses)
    return result

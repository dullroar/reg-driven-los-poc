"""Evidence-backed FIG values for newly built register snapshots.

No ordering is inferred from database identifiers. Missing evidence stays missing.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any

from los.denial_reasons import REASONS, VERSION
from los.reports.hmda_register_evidence import Evidence
from los.spec import implements
from los.workflow.events import events_of


def _scoped_decision(
    rt: Any, application_id: str, credit_request_id: str, evidence: Evidence | None, targets: tuple[str, ...]
) -> tuple[str | None, dict[str, Any]]:
    """Select a unique decision and return its scoped, immutable event payload."""
    found: dict[str, list[dict[str, Any]]] = {}
    for event in events_of(rt, application_id, "EV-10"):
        affected = event.payload.get("affected_request_ids")
        decision_id = event.payload.get("decision_id")
        if not isinstance(affected, list) or credit_request_id not in affected or not isinstance(decision_id, str):
            continue
        if rt.conn.execute(
            "SELECT 1 FROM credit_decision WHERE id = ? AND application_id = ?", (decision_id, application_id)
        ).fetchone():
            found.setdefault(decision_id, []).append(event.payload)
            if evidence is not None:
                for target in targets:
                    evidence.add(target, "record", event.event_id, name="event")
                    evidence.add(target, "record", decision_id, name="credit_decision")
    if len(found) != 1:
        return None, {}
    ((decision_id, payloads),) = found.items()
    return decision_id, payloads[0] if len(payloads) == 1 else {}


def applicant_slots(
    rt: Any, application_id: str, fact_value: Any, *, evidence: Evidence | None = None
) -> dict[str, Any]:
    primary: set[str] = set()
    secondary: set[str] = set()
    unknown = False

    def read(entity: str, entity_id: str, attribute: str) -> Any:
        if evidence is None:
            return fact_value(rt, entity, entity_id, attribute)
        return evidence.fact(rt, entity, entity_id, attribute, "applicant_slots")

    for link in rt.conn.execute(
        "SELECT id, party_id FROM application_party WHERE application_id = ?", (application_id,)
    ):
        role = read("application_party", link["id"], "role")
        if evidence is not None:
            evidence.add("applicant_slots", "record", link["id"], name="application_party")
        roles = {role} if isinstance(role, str) else set(role or [])
        if not roles or "Unknown" in roles:
            unknown = True
        if roles & {"applicant", "borrower"}:
            primary.add(link["party_id"])
        if roles & {"co_applicant", "co_borrower"}:
            secondary.add(link["party_id"])
    if primary & secondary:
        unknown = True
    applicant = next(iter(primary)) if len(primary) == 1 and not unknown else None
    co = next(iter(secondary)) if len(secondary) == 1 and not unknown else None
    state = "present" if co else "none" if not secondary and not unknown and applicant else "unknown"
    return {
        "applicant_id": applicant,
        "co_applicant_id": co,
        "co_applicant_state": state,
        "applicant_kind": read("party", applicant, "party_kind") if applicant else None,
        "co_applicant_kind": read("party", co, "party_kind") if co else None,
        "application_channel": read("application", application_id, "channel"),
        "reason": ""
        if applicant and state != "unknown"
        else "Applicant or first co-applicant order is not established.",
    }


@implements("038", "080")
def dti_cell(credit_request_id, decision_payload, action, slots, evidence=None):
    """Use only a ratio relied on in the selected credit decision."""
    all_non_natural = slots.get("applicant_kind") == "legal_entity" and (
        slots.get("co_applicant_state") == "none" or slots.get("co_applicant_kind") == "legal_entity"
    )
    if evidence is not None:
        evidence.include("fig:80", "applicant_slots", "action_taken")
    if action in {"4", "5", "6"} or all_non_natural:
        return "NA"
    reliance = decision_payload.get("dti_reliance")
    declaration = reliance.get(credit_request_id) if isinstance(reliance, dict) else None
    if not isinstance(declaration, dict):
        return None
    if declaration.get("used") is False:
        return "NA"
    identifier = declaration.get("calculation_id")
    if declaration.get("used") is not True or type(identifier) is not int:
        return None
    try:
        percent = Decimal(declaration["percent"])
    except (InvalidOperation, KeyError, ValueError, TypeError):
        return None
    if not percent.is_finite() or percent < 0:
        return None
    if evidence is not None:
        evidence.add("fig:80", "fact", identifier, name="debt_to_income_evidence")
    return format(percent, "f")


def fig_values(
    rt: Any,
    application_id: str,
    slots: dict[str, Any],
    action: str,
    fact_value: Any,
    *,
    credit_request_id: str,
    evidence: Evidence | None = None,
) -> dict[str, list[str]]:
    """Return position -> [text, reason]; blank reason and text means an eligible blank."""
    cells: dict[str, list[str]] = {}

    def put(number: int, value: str = "", reason: str = "") -> None:
        cells[str(number)] = [value, reason]
        if evidence is not None:
            target = f"fig:{number}"
            evidence.include(target, "action_taken")
            if 62 <= number <= 67 and action not in {"4", "5", "6"}:
                evidence.include(target, "applicant_slots")
            evidence.add(target, "missing" if reason else "basis", reason or "FIG score/model or denial mapping")

    def read(entity: str, identifier: str, attribute: str, *targets: str) -> Any:
        if evidence is None:
            return fact_value(rt, entity, identifier, attribute)
        return evidence.fact(rt, entity, identifier, attribute, *targets)

    score_targets = tuple(f"fig:{n}" for n in (62, 64, 65))
    if slots["co_applicant_state"] != "none":
        score_targets += tuple(f"fig:{n}" for n in (63, 66, 67))
    denial_targets = tuple(f"fig:{n}" for n in range(68, 73)) if action in {"3", "7"} else ()
    decision_id, decision_payload = (
        _scoped_decision(rt, application_id, credit_request_id, evidence, score_targets + denial_targets + ("fig:80",))
        if action not in {"4", "5", "6"}
        else (None, {})
    )
    if action in {"4", "5", "6"}:
        for number in (62, 63):
            put(number, "8888")
        for number in (64, 66):
            put(number, "9")
        for number in (65, 67):
            put(number)
    else:
        uses = read("credit_decision", decision_id, "credit_reports_used", *score_targets) if decision_id else None
        for person, score_field, model_field in ((slots["applicant_id"], 62, 64), (slots["co_applicant_id"], 63, 66)):
            if score_field == 63 and slots["co_applicant_state"] == "none":
                put(score_field, "9999")
                put(model_field, "10")
                put(model_field + 1)
                continue
            targets = tuple(f"fig:{n}" for n in (score_field, model_field, model_field + 1))
            matches: set[str] = set()
            if person and isinstance(uses, list):
                for use in uses:
                    if not isinstance(use, dict):
                        continue
                    report_id = use.get("credit_report_id")
                    report = rt.conn.execute("SELECT party_id FROM credit_report WHERE id = ?", (report_id,)).fetchone()
                    if report and report["party_id"] == person:
                        if evidence is not None:
                            for target in targets:
                                evidence.add(target, "record", report_id, name="credit_report")
                        for score_id in use.get("credit_score_ids", []):
                            if rt.conn.execute(
                                "SELECT 1 FROM credit_score WHERE id = ? AND credit_report_id = ?",
                                (score_id, report_id),
                            ).fetchone():
                                matches.add(score_id)
                                if evidence is not None:
                                    for target in targets:
                                        evidence.add(target, "record", score_id, name="credit_score")
            if len(matches) != 1:
                for number in (score_field, model_field, model_field + 1):
                    put(number, reason="A unique score used for this applicant is not established.")
                continue
            score_id = next(iter(matches))
            score = read("credit_score", score_id, "score", f"fig:{score_field}")
            model_targets = (f"fig:{model_field}", f"fig:{model_field + 1}")
            model = read("credit_score", score_id, "model_name", *model_targets)
            version = read("credit_score", score_id, "model_version", *model_targets)
            valid_score = (
                isinstance(score, int) and not isinstance(score, bool) and score not in {1111, 7777, 8888, 9999}
            )
            put(
                score_field,
                str(score) if valid_score else "",
                "" if valid_score else "The numeric score is missing or collides with a FIG status code.",
            )
            # An arbitrary model label does not establish one of the guide's named models.
            if model and version and model != "Unknown" and version != "Unknown":
                label = f"{model} {version}".strip()
                known = {
                    "equifax beacon 5.0": "1",
                    "experian fair isaac risk model v2": "2",
                    "transunion fico risk score classic 04": "3",
                    "transunion fico risk score classic 98": "4",
                    "vantagescore 2.0": "5",
                    "vantagescore 3.0": "6",
                    "fico score 9": "11",
                    "fico score 8": "12",
                    "fico score 10": "13",
                    "fico score 10t": "14",
                    "vantagescore 4.0": "15",
                }
                code = known.get(label.casefold(), "8")
                put(model_field, code)
                put(model_field + 1, label if code == "8" else "")
            else:
                put(model_field, reason="The scoring model and version are not established.")
                put(model_field + 1, reason="The scoring model and version are not established.")
    if action in {"1", "2", "4", "5", "6", "8"}:
        put(68, "10")
        for number in range(69, 73):
            put(number)
    elif action in {"3", "7"}:
        reasons = read("credit_decision", decision_id, "adverse_reasons", *denial_targets) if decision_id else None
        entries = []
        if isinstance(reasons, list):
            for position, reason in enumerate(reasons, 1):
                code = reason.get("code") if isinstance(reason, dict) else reason
                rank = reason.get("rank", position) if isinstance(reason, dict) else position
                if not isinstance(code, str) or type(rank) is not int or rank < 1:
                    entries = []
                    break
                entries.append((rank, position, code))
        entries.sort()
        codes = [REASONS.get(code) for _, _, code in entries]
        mapped = list(dict.fromkeys(item.fig_code for item in codes if item and item.fig_code))
        others = list(
            dict.fromkeys(item.other_text for item in codes if item and item.fig_code == "9" and item.other_text)
        )
        other_text = "; ".join(others)
        valid = bool(entries) and all(item and item.fig_code for item in codes) and len(mapped) <= 4
        valid = valid and all(
            isinstance(item.other_text, str) and bool(item.other_text.strip())
            for item in codes
            if item and item.fig_code == "9"
        )
        valid = valid and ("9" not in mapped or bool(other_text) and len(other_text) <= 255)
        if evidence is not None:
            for target in denial_targets:
                evidence.add(target, "basis", VERSION, name="denial_reason_mapping")
        if valid:
            for number in range(68, 72):
                put(number, mapped[number - 68] if number - 68 < len(mapped) else "")
            put(72, other_text if "9" in mapped else "")
        else:
            for number in range(68, 73):
                put(number, reason="The decision's FIG denial reasons are not established.")
    else:
        put(68, reason="The recorded action does not establish whether to report denial reasons.")
    ratio = dti_cell(credit_request_id, decision_payload, action, slots, evidence)
    if ratio is not None:
        put(80, ratio)
    return cells

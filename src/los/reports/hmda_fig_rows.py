"""Evidence-backed FIG values for newly built register snapshots.

No ordering is inferred from database identifiers. Missing evidence stays missing.
"""

from __future__ import annotations

from typing import Any


def applicant_slots(rt: Any, application_id: str, fact_value: Any) -> dict[str, Any]:
    primary: set[str] = set()
    secondary: set[str] = set()
    unknown = False
    for link in rt.conn.execute(
        "SELECT id, party_id FROM application_party WHERE application_id = ?", (application_id,)
    ):
        role = fact_value(rt, "application_party", link["id"], "role")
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
        "applicant_kind": fact_value(rt, "party", applicant, "party_kind") if applicant else None,
        "co_applicant_kind": fact_value(rt, "party", co, "party_kind") if co else None,
        "application_channel": fact_value(rt, "application", application_id, "channel"),
        "reason": ""
        if applicant and state != "unknown"
        else "Applicant or first co-applicant order is not established.",
    }


def fig_values(
    rt: Any, application_id: str, slots: dict[str, Any], action: str, fact_value: Any
) -> dict[str, list[str]]:
    """Return position -> [text, reason]; blank reason and text means an eligible blank."""
    cells: dict[str, list[str]] = {}

    def put(number: int, value: str = "", reason: str = "") -> None:
        cells[str(number)] = [value, reason]

    if action in {"4", "5", "6"}:
        for number in (62, 63):
            put(number, "8888")
        for number in (64, 66):
            put(number, "9")
        for number in (65, 67):
            put(number)
    else:
        decisions = rt.conn.execute(
            "SELECT id FROM credit_decision WHERE application_id = ?", (application_id,)
        ).fetchall()
        decision_id = decisions[0]["id"] if len(decisions) == 1 else None
        uses = fact_value(rt, "credit_decision", decision_id, "credit_reports_used") if decision_id else None
        for person, score_field, model_field in ((slots["applicant_id"], 62, 64), (slots["co_applicant_id"], 63, 66)):
            if score_field == 63 and slots["co_applicant_state"] == "none":
                put(score_field, "9999")
                put(model_field, "10")
                put(model_field + 1)
                continue
            matches: set[str] = set()
            if person and isinstance(uses, list):
                for use in uses:
                    if not isinstance(use, dict):
                        continue
                    report_id = use.get("credit_report_id")
                    report = rt.conn.execute("SELECT party_id FROM credit_report WHERE id = ?", (report_id,)).fetchone()
                    if report and report["party_id"] == person:
                        for score_id in use.get("credit_score_ids", []):
                            if rt.conn.execute(
                                "SELECT 1 FROM credit_score WHERE id = ? AND credit_report_id = ?",
                                (score_id, report_id),
                            ).fetchone():
                                matches.add(score_id)
            if len(matches) != 1:
                for number in (score_field, model_field, model_field + 1):
                    put(number, reason="A unique score used for this applicant is not established.")
                continue
            score_id = next(iter(matches))
            score = fact_value(rt, "credit_score", score_id, "score")
            model = fact_value(rt, "credit_score", score_id, "model_name")
            version = fact_value(rt, "credit_score", score_id, "model_version")
            put(
                score_field,
                str(score) if isinstance(score, int) and not isinstance(score, bool) else "",
                "" if isinstance(score, int) and not isinstance(score, bool) else "The score value is missing.",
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
    if action not in {"3", "7"}:
        put(68, "10")
        for number in range(69, 73):
            put(number)
    else:
        decisions = rt.conn.execute(
            "SELECT id FROM credit_decision WHERE application_id = ?", (application_id,)
        ).fetchall()
        reasons = (
            fact_value(rt, "credit_decision", decisions[0]["id"], "adverse_reasons") if len(decisions) == 1 else None
        )
        mapping = {"credit_history": "3", "collateral_value": "4"}
        if isinstance(reasons, list) and reasons and all(reason in mapping for reason in reasons) and len(reasons) <= 4:
            for number in range(68, 72):
                put(number, mapping[reasons[number - 68]] if number - 68 < len(reasons) else "")
            put(72)
        else:
            for number in range(68, 73):
                put(number, reason="The decision's FIG denial reasons are not established.")
    return cells

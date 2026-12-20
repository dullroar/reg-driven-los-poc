"""The HMDA register (specification Part I section E, requirements 080 and 105 to 120; gate G-08).

One register row for each reportable credit request that has a final action. `build_row` collects the values.
`validate_row` lists what is missing. `build_quarter` stores the rows of one quarter.

The row keeps facts and original internal codes. The date of final action selects the official filing guide.

The monitoring information comes only through `los.monitoring.read`. It needs the role `compliance`. A caller
without it gets `RestrictedError`, and the attempt is logged.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from los import monitoring
from los.clock import INSTITUTION_ZONE
from los.db.connection import transaction
from los.errors import ControlError, FactError, RestrictedError, WorkflowError
from los.facts import Fact
from los.reports import hmda_fig_property_values, hmda_fig_rows, hmda_fig_term_values, hmda_transmittal
from los.reports.hmda_fig_format import render_guide
from los.reports.hmda_fig_layout import Guide, load_scoped_guide, supported_year
from los.reports.hmda_fig_monitoring import WITHHELD as WITHHELD
from los.reports.hmda_fig_validation import validate_fig
from los.reports.hmda_register_evidence import Evidence
from los.rules import determinations
from los.rules.ar03_reg_z_coverage import COVERED, EXEMPT_NOT_NATURAL_PERSON, EXEMPT_PURPOSE
from los.rules.base import INDETERMINATE
from los.runtime import Runtime
from los.spec import implements
from los.types import UNKNOWN
from los.workflow.events import events_of
from los.workflow.states import ACTION_FOR_STATE, TERMINAL_STATES, status_of

REPORTABLE = "reportable"
HPML = "hpml"
REGISTER_PARTY_ROLES = frozenset({"applicant", "co_applicant", "borrower", "co_borrower"})
REGISTER_MONITORING_FIELDS = frozenset(
    {
        "ethnicity",
        "race",
        "sex",
        "age",
        "applicant_declined",
        "collected_by_observation_or_surname",
        "collection_context",
    }
)
QUARTER_PATTERN = re.compile(r"^(\d{4})Q([1-4])$")
LEI_PATTERN = re.compile(r"^[A-Z0-9]{20}$")
LOAN_ID_MAX = 23
ULI_PATTERN = re.compile(rf"[A-Z0-9]{{21,{20 + LOAN_ID_MAX}}}[0-9]{{2}}")
REQUIRED_FIELDS = (
    "uli",
    "application_date",
    "action_taken",
    "action_taken_external",
    "action_date",
    "loan_amount",
    "loan_purpose",
    "business_purpose_flag",
    "occupancy",
    "lien_status",
    "census_tract",
    "income_thousands",
)

# The register file (the layout of the filing guide).
FIG_CODES_FILE = "hmda_fig_codes.csv"
DEFERRED_FILE = Path(__file__).resolve().parents[3] / "docs" / "spec" / "deferred.csv"
YEAR_PATTERN = re.compile(r"[0-9]{4}")


# -- ULI ------------------------------------------------------------------------------------------


def _digits(text: str) -> str:
    """The ISO 7064 number text: a digit stays, a letter A to Z becomes 10 to 35."""
    return "".join(str(int(ch, 36)) for ch in text)


def uli(lei: str, loan_id: str) -> str:
    """The ULI: the LEI, the loan ID, and two check digits (ISO 7064 MOD 97-10, as in Regulation C Appendix C).

    The LEI has 20 letters and digits. The loan ID has 1 to 23 letters and digits. Lower case becomes capitals.
    """
    lei, loan_id = lei.strip().upper(), loan_id.strip().upper()
    if not LEI_PATTERN.match(lei):
        raise FactError("The LEI must have 20 letters and digits.")
    if not re.fullmatch(rf"[A-Z0-9]{{1,{LOAN_ID_MAX}}}", loan_id):
        raise FactError(f"The loan ID must have 1 to {LOAN_ID_MAX} letters and digits.")
    base = lei + loan_id
    check = 98 - int(_digits(base) + "00") % 97
    return f"{base}{check:02d}"


def check_uli(value: str) -> bool:
    """True when `value` is a ULI with a correct check digit pair."""
    if not isinstance(value, str) or not ULI_PATTERN.fullmatch(value):
        return False
    return int(_digits(value)) % 97 == 1


def loan_id_for(credit_request_id: str) -> str:
    """The loan ID part of the ULI for a credit request: its ID in capitals and digits, or a stable short hash."""
    cleaned = re.sub(r"[^A-Za-z0-9]", "", credit_request_id).upper()
    if 0 < len(cleaned) <= LOAN_ID_MAX:
        return cleaned
    return hashlib.sha256(credit_request_id.encode()).hexdigest().upper()[:LOAN_ID_MAX]


# -- quarters -------------------------------------------------------------------------------------


def quarter_bounds(quarter: str) -> tuple[date, date]:
    """The first and the last day of a quarter such as `2027Q1`."""
    found = QUARTER_PATTERN.match(quarter or "")
    if found is None:
        raise FactError(f"'{quarter}' is not a quarter. Use the form 2027Q1.")
    year, number = int(found.group(1)), int(found.group(2))
    start = date(year, 3 * number - 2, 1)
    end = date(year + 1, 1, 1) if number == 4 else date(year, 3 * number + 1, 1)
    return start, date.fromordinal(end.toordinal() - 1)


def is_locked(rt: Runtime, quarter: str) -> bool:
    return rt.conn.execute("SELECT 1 FROM hmda_quarter_lock WHERE quarter = ?", (quarter,)).fetchone() is not None


def fact_value(rt: Runtime, entity: str, entity_id: str, attribute: str) -> Any:
    found = rt.store.get(entity, entity_id, attribute)
    if found is None or found.value == UNKNOWN:
        return None
    return found.value


def request_ids(rt: Runtime, application_id: str) -> list[str]:
    rows = rt.conn.execute("SELECT id FROM credit_request WHERE application_id = ? ORDER BY rowid", (application_id,))
    return [row["id"] for row in rows.fetchall()]


def is_excluded(rt: Runtime, credit_request_id: str) -> bool:
    return (
        rt.conn.execute("SELECT 1 FROM hmda_exclusion WHERE credit_request_id = ?", (credit_request_id,)).fetchone()
        is not None
    )


@dataclass(frozen=True)
class FinalAction:
    application_id: str
    credit_request_id: str
    action: str | None
    action_date: date | None
    state: str
    assessment: str
    reason: str


def _denial_under_review(rt: Runtime, application_id: str, taken_on: date) -> bool:
    events = events_of(rt, application_id, "state_changed")
    for index, event in enumerate(events):
        if event.payload.get("to") != "denied" or event.occurred_at.date() != taken_on:
            continue
        later = events[index + 1 :]
        if (
            len(later) == 1
            and later[0].payload.get("from") == "denied"
            and later[0].payload.get("to") == "under_review"
        ):
            return True
    return False


def _denial_reversed(rt: Runtime, application_id: str, taken_on: date) -> bool:
    events = events_of(rt, application_id)
    for index, event in enumerate(events):
        if event.event_type != "state_changed" or event.payload.get("to") != "denied":
            continue
        if event.occurred_at.date() != taken_on:
            continue
        later = events[index + 1 :]
        transitions = [e for e in later if e.event_type == "state_changed"]
        if len(transitions) != 2:
            continue
        review, reversal = transitions
        if (review.payload.get("from"), review.payload.get("to")) != ("denied", "under_review"):
            continue
        if (reversal.payload.get("from"), reversal.payload.get("to")) != ("under_review", "underwriting"):
            continue
        review_index, reversal_index = later.index(review), later.index(reversal)
        if any(
            e.event_type == "committee_decision_made" and e.payload.get("upheld") is False
            for e in later[review_index + 1 : reversal_index]
        ):
            return True
    return False


def classify_final_actions(rt: Runtime, quarter: str) -> list[FinalAction]:
    """Classify recorded actions before applying AR-08 or any exclusion."""
    start, end = quarter_bounds(quarter)
    found: list[FinalAction] = []
    for app in rt.conn.execute("SELECT id FROM application ORDER BY rowid").fetchall():
        application_id = app["id"]
        action = fact_value(rt, "application", application_id, "action_taken")
        taken_on = fact_value(rt, "application", application_id, "action_taken_date")
        state = status_of(rt, application_id)
        valid_date = type(taken_on) is date
        if valid_date and not start <= taken_on <= end:
            continue
        if not action and not valid_date and state not in TERMINAL_STATES:
            continue
        assessment, reason = "consistent", ""
        if not valid_date:
            assessment, reason = (
                "unverified",
                "No valid final action date is recorded. The reporting quarter is not established.",
            )
        elif not action:
            assessment, reason = "unverified", "A date is recorded for this quarter, but the final action is missing."
        elif action == "denied" and state == "under_review":
            if not _denial_under_review(rt, application_id, taken_on):
                assessment, reason = (
                    "unverified",
                    "The denial and later review are not established by dated workflow events.",
                )
        elif action == "denied" and state == "underwriting":
            if _denial_reversed(rt, application_id, taken_on):
                assessment, reason = (
                    "unverified",
                    "The recorded denial has returned to underwriting; review the reversal.",
                )
            else:
                assessment, reason = "conflict", "The recorded denial conflicts with workflow status 'underwriting'."
        elif action not in ACTION_FOR_STATE.values():
            assessment, reason = "unverified", f"The workflow does not establish the recorded action '{action}'."
        elif ACTION_FOR_STATE.get(state) != action:
            assessment, reason = "conflict", f"The recorded action '{action}' conflicts with workflow status '{state}'."
        for request_id in request_ids(rt, application_id):
            found.append(
                FinalAction(
                    application_id, request_id, action, taken_on if valid_date else None, state, assessment, reason
                )
            )
    return found


def final_actions(rt: Runtime, quarter: str) -> list[tuple[str, str]]:
    """`(application_id, credit_request_id)` of each reportable credit request with a final action in the quarter."""
    found: list[tuple[str, str]] = []
    for item in classify_final_actions(rt, quarter):
        if (
            item.action is not None
            and item.action_date is not None
            and determinations.effective_outcome(rt.conn, "AR-08", item.credit_request_id) == REPORTABLE
            and not is_excluded(rt, item.credit_request_id)
        ):
            found.append((item.application_id, item.credit_request_id))
    return found


# -- the row --------------------------------------------------------------------------------------


def _text(value: Any) -> Any:
    if isinstance(value, Decimal):
        return format(value, "f")
    if isinstance(value, date):
        return value.isoformat()
    return value


def _loan_amount(rt: Runtime, credit_request_id: str, evidence: Evidence | None = None) -> Decimal | None:
    for attribute in ("note_amount", "commitment_amount", "approved_amount", "requested_amount"):
        value = (
            evidence.fact(rt, "credit_request", credit_request_id, attribute, "loan_amount")
            if evidence
            else fact_value(rt, "credit_request", credit_request_id, attribute)
        )
        if value is not None:
            return value
    return None


def _application_date(rt: Runtime, application_id: str, evidence: Evidence | None = None) -> date | None:
    received = (
        evidence.fact(rt, "application", application_id, "received_at", "application_date")
        if evidence
        else fact_value(rt, "application", application_id, "received_at")
    )
    if received is None:
        return None
    if hasattr(received, "astimezone"):
        return received.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
    return received


def chosen_link(rt: Runtime, credit_request_id: str, evidence: Evidence | None = None) -> tuple[str, str] | None:
    """`(link_id, collateral_id)` of the dwelling that the register describes: the first Regulation C dwelling."""
    links = rt.conn.execute(
        "SELECT id, collateral_id FROM collateral_link WHERE credit_request_id = ? ORDER BY rowid", (credit_request_id,)
    ).fetchall()
    for link in links:
        if evidence:
            evidence.add("collateral_selection", "entity", link["id"], name="collateral_link")
            evidence.add("collateral_selection", "entity", link["collateral_id"], name="collateral")
        flags = (
            evidence.determination(
                rt,
                "AR-02",
                link["collateral_id"],
                "occupancy",
                "lien_status",
                "census_tract",
                "collateral_selection",
            )
            if evidence
            else determinations.current(rt.conn, "AR-02", link["collateral_id"])
        )
        if flags is not None and flags.details.get("dwelling_reg_c") is True:
            return link["id"], link["collateral_id"]
    return (links[0]["id"], links[0]["collateral_id"]) if links else None


def applicant_ids(rt: Runtime, application_id: str, evidence: Evidence | None = None) -> list[str]:
    """The applicants and borrowers, without parties that only act in another capacity."""
    rows = rt.conn.execute(
        "SELECT id, party_id FROM application_party WHERE application_id = ? ORDER BY rowid", (application_id,)
    ).fetchall()
    found: list[str] = []
    for row in rows:
        role = (
            evidence.fact(rt, "application_party", row["id"], "role", "income_thousands", "monitoring")
            if evidence
            else fact_value(rt, "application_party", row["id"], "role")
        )
        roles = {role} if isinstance(role, str) else set(role or [])
        if roles.isdisjoint(REGISTER_PARTY_ROLES):
            continue
        if row["party_id"] not in found:
            found.append(row["party_id"])
    return found


def income_inputs(rt: Runtime, party_ids: Iterable[str], evidence: Evidence | None = None) -> list[Fact]:
    """The income fact from the newest dated statement with a value for each applicant."""
    facts = []
    for party_id in party_ids:
        statements = rt.conn.execute(
            "SELECT id FROM financial_statement WHERE party_id = ? ORDER BY rowid", (party_id,)
        ).fetchall()
        dated = []
        for statement in statements:
            statement_id = statement["id"]
            fact = rt.store.get("financial_statement", statement_id, "income_relied_on")
            if evidence:
                evidence.fact(rt, "financial_statement", statement_id, "income_relied_on", "income_thousands")
            if fact is not None and fact.value != UNKNOWN:
                end = (
                    evidence.fact(rt, "financial_statement", statement_id, "period_end", "income_thousands")
                    if evidence
                    else fact_value(rt, "financial_statement", statement_id, "period_end")
                ) or date.min
                dated.append((end, statement_id, fact))
        if dated:
            facts.append(max(dated, key=lambda item: item[:2])[2])
    return facts


def income_thousands(facts: list[Fact]) -> str | None:
    """The income in thousands, rounded half up. `None` when no figure exists."""
    if not facts:
        return None
    total = sum((fact.value for fact in facts), Decimal(0))
    return format((total / 1000).quantize(Decimal(1), rounding=ROUND_HALF_UP), "f")


def _rate_spreads(rt: Runtime, credit_request_id: str, evidence: Evidence | None = None) -> list[Decimal | None]:
    rows = rt.conn.execute(
        "SELECT id FROM pricing_terms WHERE credit_request_id = ? ORDER BY rowid DESC", (credit_request_id,)
    ).fetchall()
    return [
        evidence.fact(rt, "pricing_terms", row["id"], "rate_spread", "pricing_spread_inputs")
        if evidence
        else fact_value(rt, "pricing_terms", row["id"], "rate_spread")
        for row in rows
    ]


def _fig_rate_spread(
    rt: Runtime, credit_request_id: str, spreads: list[Decimal | None], evidence: Evidence | None = None
) -> list[str]:
    coverage = (
        evidence.effective_outcome(rt, "AR-03", credit_request_id, "fig:59")
        if evidence
        else determinations.effective_outcome(rt.conn, "AR-03", credit_request_id)
    )
    if coverage in {EXEMPT_PURPOSE, EXEMPT_NOT_NATURAL_PERSON}:
        return ["NA", ""]
    if coverage != COVERED:
        return ["", "The register does not establish Regulation Z coverage for the reported rate spread."]
    if evidence is not None:
        evidence.include("fig:59", "pricing_spread_inputs")
    if len(spreads) == 1 and spreads[0] is not None:
        return [format(spreads[0], "f"), ""]
    return ["", "The register does not identify one Regulation Z APR and APOR spread for the reported action."]


@implements("080", "105")
def build_row(
    rt: Runtime, credit_request_id: str, *, by: str, user_roles: Iterable[str], evidence: Evidence | None = None
) -> dict[str, Any]:
    """The register row of one credit request. It needs AR-08 `reportable` and a final action.

    A value that no fact gives is `None`: `validate_row` names it. The monitoring information needs the role
    `compliance` (`RestrictedError` otherwise; the monitoring store logs the attempt).
    """
    roles = tuple(user_roles)
    owner = rt.conn.execute("SELECT application_id FROM credit_request WHERE id = ?", (credit_request_id,)).fetchone()
    if owner is None:
        raise WorkflowError(f"The credit request '{credit_request_id}' does not exist.")
    application_id = owner["application_id"]
    if evidence:
        evidence.add("application_id", "entity", application_id, name="application")
        evidence.add("credit_request_id", "entity", credit_request_id, name="credit_request")
        evidence.add("uli", "entity", credit_request_id, name="credit_request")
        evidence.fact(rt, "application", application_id, "status", "action_taken")
    ar08 = (
        evidence.determination(rt, "AR-08", credit_request_id, "loan_purpose", "business_purpose_flag")
        if evidence
        else determinations.current(rt.conn, "AR-08", credit_request_id)
    )
    ar08_effective = (
        evidence.effective_outcome(rt, "AR-08", credit_request_id, "loan_purpose", "business_purpose_flag")
        if evidence
        else determinations.effective_outcome(rt.conn, "AR-08", credit_request_id)
    )
    if ar08 is None or ar08_effective != REPORTABLE:
        raise WorkflowError(f"The credit request '{credit_request_id}' is not reportable under AR-08.")
    action = (
        evidence.fact(rt, "application", application_id, "action_taken", "action_taken", "action_taken_external")
        if evidence
        else fact_value(rt, "application", application_id, "action_taken")
    )
    if action is None:
        raise WorkflowError(f"The application '{application_id}' has no final action yet.")

    code = next((c for c in rt.catalog.codes("ActionTaken") if c.code == action), None)
    link = chosen_link(rt, credit_request_id, evidence)
    link_id, collateral_id = link if link else (None, None)
    lien = (
        (
            evidence.fact(rt, "collateral_link", link_id, "lien_position", "lien_status")
            if evidence
            else fact_value(rt, "collateral_link", link_id, "lien_position")
        )
        if link_id
        else None
    )
    ar05 = (
        evidence.effective_outcome(rt, "AR-05", credit_request_id, "hpml", "rate_spread")
        if evidence
        else determinations.effective_outcome(rt.conn, "AR-05", credit_request_id)
    )
    is_hpml = None if ar05 in (None, INDETERMINATE) else ar05 == HPML
    action_date = (
        evidence.fact(rt, "application", application_id, "action_taken_date", "action_date", "uli")
        if evidence
        else fact_value(rt, "application", application_id, "action_taken_date")
    )
    reporting_year = action_date.year if isinstance(action_date, date) else None
    lei = (
        (
            evidence.parameter(rt, "hmda_lei", f"{reporting_year:04d}-12-31", "uli")
            if evidence
            else rt.params.get("hmda_lei", f"{reporting_year:04d}-12-31")
        )
        if reporting_year
        else None
    )
    loan_amount = _loan_amount(rt, credit_request_id, evidence)
    applicants = applicant_ids(rt, application_id, evidence)
    spreads = _rate_spreads(rt, credit_request_id, evidence)
    if evidence is not None and is_hpml:
        evidence.include("rate_spread", "pricing_spread_inputs")

    row: dict[str, Any] = {
        "application_id": application_id,
        "credit_request_id": credit_request_id,
        "uli": uli(str(lei[0]), loan_id_for(credit_request_id)) if lei else None,
        "application_date": _application_date(rt, application_id, evidence),
        "action_taken": action,
        "action_taken_external": code.external_code if code and code.external_code else None,
        "action_date": action_date,
        "loan_amount": loan_amount,
        "loan_purpose": ar08.details.get("hmda_purpose") or None,
        "business_purpose_flag": ar08.details.get("hmda_business_purpose_flag"),
        "occupancy": (
            evidence.fact(rt, "collateral", collateral_id, "occupancy", "occupancy")
            if evidence
            else fact_value(rt, "collateral", collateral_id, "occupancy")
        )
        if collateral_id
        else None,
        "lien_status": lien,
        "census_tract": (
            evidence.fact(rt, "collateral", collateral_id, "census_tract", "census_tract")
            if evidence
            else fact_value(rt, "collateral", collateral_id, "census_tract")
        )
        if collateral_id
        else None,
        "hpml": is_hpml,
        "rate_spread": next((value for value in spreads if value is not None), None) if is_hpml else None,
        "income_thousands": income_thousands(income_inputs(rt, applicants, evidence)),
    }
    row = {key: _text(value) for key, value in row.items()}
    row["applicant_slots"] = hmda_fig_rows.applicant_slots(rt, application_id, fact_value, evidence=evidence)
    row["fig_values"] = hmda_fig_rows.fig_values(
        rt,
        application_id,
        row["applicant_slots"],
        row["action_taken_external"],
        fact_value,
        credit_request_id=credit_request_id,
        evidence=evidence,
    )
    from los.reports.hmda_originator import originator_cell

    originator = originator_cell(rt, credit_request_id, action_date, evidence)
    if originator is not None:
        row["fig_values"]["95"] = originator
    reverse = (
        evidence.fact(rt, "credit_request", credit_request_id, "reverse_mortgage", "fig:59", "fig:108")
        if evidence
        else fact_value(rt, "credit_request", credit_request_id, "reverse_mortgage")
    )
    if row["action_taken_external"] in {"1", "2", "8"}:
        if evidence is not None:
            evidence.include("fig:59", "action_taken")
        if reverse is True:
            row["fig_values"]["59"] = ["NA", ""]
        else:
            spread = _fig_rate_spread(rt, credit_request_id, spreads, evidence)
            row["fig_values"]["59"] = (
                spread
                if reverse is False or spread[0] == "NA"
                else ["", "The reverse mortgage status is not established for this rate spread."]
            )
    if isinstance(reverse, bool):
        row["fig_values"]["108"] = ["1" if reverse else "2", ""]
    form = (
        evidence.fact(rt, "credit_request", credit_request_id, "credit_form", "fig:109")
        if evidence
        else fact_value(rt, "credit_request", credit_request_id, "credit_form")
    )
    if form in {"open_end", "closed_end"}:
        row["fig_values"]["109"] = ["1" if form == "open_end" else "2", ""]
    row["fig_values"].update(
        hmda_fig_term_values.term_cells(
            rt, credit_request_id, row["action_taken_external"], fact_value, evidence=evidence
        )
    )
    if link_id and collateral_id:
        property_values = hmda_fig_property_values.property_cells(
            rt, credit_request_id, link_id, collateral_id, fact_value, evidence=evidence
        )
        row["fig_values"].update(property_values)
        affordable_units = property_values.get("92", ["", ""])[0]
        if affordable_units.isdecimal():
            row["fig_values"]["80"] = ["NA", ""]
            if evidence is not None:
                evidence.include("fig:80", "fig:92")
    from los.reports.hmda_cost_fields import apply_cost_fields

    if isinstance(action_date, date):
        coverage = None
        if row["action_taken_external"] == "1":
            coverage = (
                evidence.effective_outcome(
                    rt, "AR-04", credit_request_id, "fig:73", "fig:75", "fig:76", "fig:77", "fig:78"
                )
                if evidence
                else determinations.effective_outcome(rt.conn, "AR-04", credit_request_id)
            )
        cutoff = quarter_bounds(f"{action_date.year}Q{(action_date.month - 1) // 3 + 1}")[1]
        apply_cost_fields(rt, row, cutoff, evidence=evidence, disclosure_not_required=coverage == "not_covered")
    # The monitoring store logs each read and refuses a caller without the role.
    row["monitoring"] = {}
    for party_id in applicants:
        fact_ids: dict[str, int] = {}
        values = monitoring.read(rt, application_id, party_id, by=by, user_roles=roles, fact_ids=fact_ids)
        row["monitoring"][party_id] = {
            key: _text(value) for key, value in values.items() if key in REGISTER_MONITORING_FIELDS
        }
        if evidence:
            for key, fact_id in fact_ids.items():
                if key in REGISTER_MONITORING_FIELDS:
                    evidence.add(f"monitoring:{party_id}:{key}", "fact", fact_id)
    if evidence is not None:
        for field in ("occupancy", "lien_status", "census_tract"):
            evidence.include(field, "collateral_selection")
        evidence.close(row)
    return row


@implements("080")
def validate_row(row: dict[str, Any]) -> list[str]:
    """The problems of a row: each required field that is absent, and a bad ULI. An empty list means valid."""
    problems = [f"{name} is missing" for name in REQUIRED_FIELDS if row.get(name) is None or row.get(name) == ""]
    if row.get("uli") and not check_uli(str(row["uli"])):
        problems.append("uli has a wrong check digit")
    if row.get("hpml") is None:
        problems.append("hpml is not determined")
    elif row["hpml"] is True and row.get("rate_spread") in (None, ""):
        problems.append("rate_spread is missing")
    monitored = row.get("monitoring")
    if not isinstance(monitored, dict) or not monitored or any(not values for values in monitored.values()):
        problems.append("monitoring is missing")
    return problems


@implements("080")
def build_quarter(rt: Runtime, quarter: str, *, by: str, user_roles: Iterable[str]) -> list[dict[str, Any]]:
    """Build and store the register rows of the quarter. Return the rows. A locked quarter is refused.

    A row that can not be built is stored with `validated` 0 and the reason in `problems`, so that G-08 blocks.
    `RestrictedError` (a caller without the role `compliance`) is never caught.
    """
    quarter_bounds(quarter)
    if is_locked(rt, quarter):
        raise ControlError(f"The quarter {quarter} is locked.", spec_ids=("G-08",))
    roles = tuple(user_roles)
    # A refused monitoring read logs outside the transaction and must survive the refusal.
    if monitoring.READ_ROLE not in roles:
        preview_quarter(rt, quarter, by=by, user_roles=roles)
        # An empty preview has no party read to refuse. It still does not authorize a rebuild.
        monitoring.log_refused_read(rt, by=by, user_roles=roles, reason="Only compliance can build the register.")
        raise RestrictedError("Only compliance can build the register.", spec_ids=("MI-2",))
    evidence_by_request: dict[str, Evidence] = {}
    with transaction(rt.conn):
        rows = preview_quarter(rt, quarter, by=by, user_roles=roles, _evidence_sink=evidence_by_request)
        return _store_quarter(rt, quarter, rows, evidence_by_request=evidence_by_request)


def preview_quarter(
    rt: Runtime, quarter: str, *, by: str, user_roles: Iterable[str], _evidence_sink: dict[str, Evidence] | None = None
) -> list[tuple[dict, list[str]]]:
    """Compute open register rows and their problems."""
    quarter_bounds(quarter)
    roles = tuple(user_roles)
    rows: list[tuple[dict[str, Any], list[str]]] = []
    classifications = {item.credit_request_id: item for item in classify_final_actions(rt, quarter)}
    for application_id, credit_request_id in final_actions(rt, quarter):
        evidence = None
        if _evidence_sink is not None:
            evidence = Evidence()
            _evidence_sink[credit_request_id] = evidence
        try:
            row = build_row(rt, credit_request_id, by=by, user_roles=roles, evidence=evidence)
            problems = validate_row(row)
        except (FactError, WorkflowError) as error:
            row, problems = {"application_id": application_id, "credit_request_id": credit_request_id}, [error.message]
        item = classifications[credit_request_id]
        if item.assessment != "consistent":
            problems.append(f"Application {application_id}, credit request '{credit_request_id}': {item.reason}")
        rows.append((row, problems))
    return rows


def rebuild_request(rt: Runtime, quarter: str, request_id: str, *, by: str, user_roles: Iterable[str]) -> dict:
    """Replace only the specified open row and its lineage; retain other rows and completion history."""
    quarter_bounds(quarter)
    if is_locked(rt, quarter):
        raise ControlError(f"The quarter {quarter} is locked.", spec_ids=("G-08",))
    if monitoring.READ_ROLE not in tuple(user_roles):
        raise RestrictedError("Only compliance can rebuild a register row.", spec_ids=("MI-2",))
    matches = [(app, req) for app, req in final_actions(rt, quarter) if req == request_id]
    if len(matches) != 1:
        raise WorkflowError("The exact reportable request and final action are required.")
    application_id, _ = matches[0]
    item = next(x for x in classify_final_actions(rt, quarter) if x.credit_request_id == request_id)
    if item.assessment != "consistent":
        raise WorkflowError("The final action is not established consistently.")
    evidence = Evidence()
    row = build_row(rt, request_id, by=by, user_roles=user_roles, evidence=evidence)
    problems = validate_row(row)
    with transaction(rt.conn):
        rt.conn.execute("DELETE FROM hmda_register_row WHERE credit_request_id=? AND quarter=?", (request_id, quarter))
        rt.conn.execute(
            'INSERT INTO hmda_register_row (application_id, credit_request_id, quarter, "row", '
            "validated, problems, built_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                application_id,
                request_id,
                quarter,
                json.dumps(row, sort_keys=True, default=str),
                0 if problems else 1,
                json.dumps(problems),
                rt.clock.now().isoformat(),
            ),
        )
        rt.conn.execute(
            "INSERT INTO hmda_register_lineage VALUES (?, ?, ?)",
            (request_id, quarter, json.dumps(evidence.source(), sort_keys=True)),
        )
    return row


def _store_quarter(
    rt: Runtime,
    quarter: str,
    rows: list[tuple[dict, list[str]]],
    *,
    evidence_by_request: dict[str, Evidence] | None = None,
) -> list[dict]:
    with transaction(rt.conn):
        # Replace the full open quarter, including removal of requests that are no longer reportable.
        rt.conn.execute("DELETE FROM hmda_register_row WHERE quarter = ?", (quarter,))
        for row, problems in rows:
            rt.conn.execute(
                'INSERT INTO hmda_register_row (application_id, credit_request_id, quarter, "row",'
                " validated, problems, built_at) VALUES (?,?,?,?,?,?,?)",
                (
                    row["application_id"],
                    row["credit_request_id"],
                    quarter,
                    json.dumps(row, sort_keys=True, default=str),
                    0 if problems else 1,
                    json.dumps(problems),
                    rt.clock.now().isoformat(),
                ),
            )
            if evidence_by_request is not None:
                evidence = evidence_by_request[row["credit_request_id"]]
                rt.conn.execute(
                    "INSERT INTO hmda_register_lineage (credit_request_id, quarter, sources) VALUES (?, ?, ?)",
                    (row["credit_request_id"], quarter, json.dumps(evidence.source(), sort_keys=True)),
                )
    return [row for row, _ in rows]


# -- the quarters ---------------------------------------------------------------------------------


def year_quarters(year: str) -> list[str]:
    """The four quarters of a year such as `2027`."""
    if not YEAR_PATTERN.fullmatch(year or "") or not 1 <= int(year) < 9999:
        raise FactError(f"'{year}' is not a year. Use the form 2027.")
    return [f"{year}Q{number}" for number in range(1, 5)]


def _stored_rows(rt: Runtime, quarter: str) -> list[dict[str, Any]]:
    found = rt.conn.execute(
        'SELECT "row" FROM hmda_register_row WHERE quarter = ? ORDER BY credit_request_id', (quarter,)
    ).fetchall()
    return [json.loads(item["row"]) for item in found]


def quarters_with_rows(rt: Runtime) -> list[dict[str, Any]]:
    """The four quarters of each year that has a register row: `{"year", "quarter", "locked", "row_count"}`.

    A locked quarter counts its stored rows. An open quarter counts its reportable final actions. This reads no
    monitoring information.
    """
    years = {row["quarter"][:4] for row in rt.conn.execute("SELECT quarter FROM hmda_register_row").fetchall()}
    for app in rt.conn.execute("SELECT id FROM application").fetchall():
        taken_on = fact_value(rt, "application", app["id"], "action_taken_date")
        if isinstance(taken_on, date):
            years.add(f"{taken_on.year:04d}")
    found = []
    for year in sorted(years):
        items = []
        for quarter in year_quarters(year):
            locked = is_locked(rt, quarter)
            count = len(_stored_rows(rt, quarter) if locked else final_actions(rt, quarter))
            items.append({"year": year, "quarter": quarter, "locked": locked, "row_count": count})
        if any(item["row_count"] for item in items):
            found += items
    return found


# -- the file -------------------------------------------------------------------------------------


@dataclass(frozen=True)
class FileField:
    """One field of the file, from `hmda_fig_codes.csv`.

    `source` names the value that the product holds for the field. It is empty when the product holds none.
    `codes` gives the code of the filing guide for each internal code. An empty code means that the guide has no
    equal code. The key "" holds the code of a field with a fixed value.
    """

    number: int
    name: str
    requirement: str
    source: str
    codes: dict[str, str]


def load_layout(reference_dir: str | Path) -> dict[int, list[FileField]]:
    """The fields of record 1 (transmittal sheet) and record 2 (register), each in the order of the guide."""
    found: dict[int, dict[int, FileField]] = {1: {}, 2: {}}
    with (Path(reference_dir) / FIG_CODES_FILE).open(encoding="utf-8", newline="") as handle:
        for line in csv.DictReader(handle):
            number = int(line["field_number"])
            item = found[int(line["record"])].setdefault(
                number, FileField(number, line["field_name"], line["requirement"], line["register_value"], {})
            )
            if line["internal_code"] or line["fig_code"]:
                item.codes[line["internal_code"]] = line["fig_code"]
    return {record: [fields[number] for number in sorted(fields)] for record, fields in found.items()}


def deferred_reasons(path: Path | None = None) -> dict[str, str]:
    """The reason of each deferred requirement, from `docs/spec/deferred.csv`."""
    with (path or DEFERRED_FILE).open(encoding="utf-8", newline="") as handle:
        return {line["id"]: line["reason"] for line in csv.DictReader(handle)}


@implements("080")
def lar_text(rt: Runtime, year: str, rows: list[dict[str, Any]], *, withheld: bool) -> tuple[str, list[dict]]:
    """Return draft FIG text and field gaps without guessing another year's layout."""
    guide = load_scoped_guide(rt, year)
    return _render(rt, guide, rows, withheld=withheld)


def _render(
    rt: Runtime, guide: Guide | None, rows: list[dict[str, Any]], *, withheld: bool, include_demo_identity: bool = False
) -> tuple[str, list[dict]]:
    if guide is None:
        return "", []
    return render_guide(
        guide,
        load_layout(rt.reference_dir),
        hmda_transmittal.profile(rt, str(guide.year), include_demo_identity=include_demo_identity),
        rows,
        deferred_reasons(),
        withheld=withheld,
        check_uli=check_uli,
    )


@implements("080", "127")
def lar_file(rt: Runtime, year: str, *, by: str, user_roles: Iterable[str], draft: bool = False) -> dict[str, Any]:
    """Return the annual draft and review status. A lock preserves data; it is not a filing review.

    A locked quarter gives its stored rows. `WorkflowError` for a quarter that is not locked, unless `draft` is true:
    then that quarter gives a preview, which only the role compliance can make. A user without that role gets no
    monitoring value. A user with the role leaves one line on the access log for each party of a stored row.
    """
    roles = tuple(user_roles)
    quarters = year_quarters(year)
    open_quarters = [quarter for quarter in quarters if not is_locked(rt, quarter)]
    if open_quarters and not draft:
        raise WorkflowError(
            f"These quarters are not locked: {', '.join(open_quarters)}. Lock them, or ask for a draft file."
        )
    allowed = monitoring.READ_ROLE in roles
    rows: list[dict[str, Any]] = []
    for quarter in quarters:
        if quarter in open_quarters:
            rows += [row for row, _ in preview_quarter(rt, quarter, by=by, user_roles=roles)]
            continue
        for row in _stored_rows(rt, quarter):
            if not allowed:
                row.pop("monitoring", None)
            for party_id in row.get("monitoring") or {}:
                # The values come from the stored row. This call writes the read to the access log.
                monitoring.read(rt, row["application_id"], party_id, by=by, user_roles=roles)
            rows.append(row)
    # Annual cost fields use the annual reporting cutoff. The locked quarter rows remain unchanged.
    from los.reports.hmda_cost_fields import apply_cost_fields

    cost_field_sources = []
    for row in rows:
        cells = row.get("fig_values", {})
        # Stored NA cells carry the quarter's documented scope into the annual view.
        disclosure_not_required = row.get("action_taken_external") == "1" and all(
            cells.get(number) == ["NA", ""] for number in ("73", "75", "76", "77")
        )
        source = apply_cost_fields(rt, row, date(int(year), 12, 31), disclosure_not_required=disclosure_not_required)
        if source:
            cost_field_sources.append({"credit_request_id": row["credit_request_id"], **source})
    guide = load_scoped_guide(rt, year)
    content, gaps = _render(rt, guide, rows, withheld=not allowed, include_demo_identity=draft)
    # The configured transmittal LEI is not independent filing registration evidence.
    # The Farm Credit demonstration has no independently established exemption election.
    validation = (
        validate_fig(content, guide, reference_dir=rt.reference_dir)
        if guide
        else {"ran": [], "findings": [], "not_run": []}
    )
    pending = bool(validation["not_run"])
    rejected = bool(gaps or validation["findings"])
    is_draft = bool(draft or open_quarters or not allowed or not guide or pending or rejected)
    review = (
        ("source_unavailable" if supported_year(year) else "unsupported_year")
        if not guide
        else "edits_pending"
        if pending
        else "checks_failed"
        if rejected
        else "checked"
    )
    return {
        "year": year,
        "draft": is_draft,
        "locked": not open_quarters,
        "redacted": not allowed,
        "guide": {"year": guide.year, "version": guide.version, "url": guide.url} if guide else None,
        "filing_review": review,
        "validation": validation,
        "cost_field_sources": cost_field_sources,
        "file_name": f"hmda-lar-{year}{'-DRAFT' if is_draft else ''}.txt",
        "content": content,
        "line_count": len(rows) + 1 if guide else 0,
        "gaps": gaps,
    }


def document_exclusion(rt: Runtime, credit_request_id: str, reason: str, *, by: str) -> None:
    """Record why a credit request stays off the register (G-08 accepts it in place of a row)."""
    if not reason.strip() or not by:
        raise ControlError("An exclusion needs a reason and the user who documents it.", spec_ids=("G-08",))
    with transaction(rt.conn):
        rt.conn.execute(
            "INSERT OR REPLACE INTO hmda_exclusion (credit_request_id, reason, documented_by) VALUES (?,?,?)",
            (credit_request_id, reason.strip(), by),
        )
        rt.conn.execute(
            "DELETE FROM hmda_register_row WHERE credit_request_id = ? AND NOT EXISTS"
            " (SELECT 1 FROM hmda_quarter_lock WHERE quarter = hmda_register_row.quarter)",
            (credit_request_id,),
        )

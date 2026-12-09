"""The gates before consummation, disbursement and booking (G-05 to G-07).

Blocker codes (the part before `{n}` is fixed; a determination or a condition adds its own code):

- G-05: `G05_INDETERMINATE_DETERMINATION`, `G05_BEFORE_EARLIEST_CONSUMMATION_DATE`, `DL-13_NOT_MET` to
  `DL-34_NOT_MET` (the condition deadlines of `CONDITION_RULES`), `G05_AT_RISK_DISCLOSURE_MISSING`,
  `G05_JOINT_INTENT_EVIDENCE_MISSING`, `G05_SIGNING_AUTHORITY_MISSING`, `G05_TERMS_MISSING`, `G05_TERMS_DIFFER`,
  `G05_FLOOD_COVERAGE_SHORT`.
- G-06: `G06_DISBURSEMENT_UNKNOWN`, `G06_STATUS`, `G06_LIEN_POSITION_NOT_CONFIRMED`,
  `G06_FLOOD_POLICY_NOT_IN_FORCE`, `G06_FLOOD_COVERAGE_SHORT`, `G06_HAZARD_INSURANCE_MISSING`,
  `G06_CONTRIBUTED_CAPITAL_NOT_VERIFIED`,
  `G06_PAYEE_NOT_VERIFIED`, `G06_NOT_AUTHORIZED`, `G06_AUTHORIZER_IS_RELEASER`, `G06_PAYEE_CHANGER_IS_RELEASER`,
  and the determination codes for AR-16 and AR-19.
- G-07: `G07_LOAN_UNKNOWN`, `G07_TERMS_MISSING`, `G07_TERMS_DIFFER`, `G07_GL_ACCOUNT_MAP_MISSING`,
  `G07_CALL_REPORT_CATEGORY_MISSING`, `G07_RISK_WEIGHT_MISSING`, `G07_CECL_SEGMENT_MISSING`,
  `G07_YBS_FLAGS_MISSING`, `G07_SNAPSHOT_EXISTS`.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

from los.controls import CHANGE_PAYEE_VS_RELEASE, check_duty_pair
from los.deadlines.conditions import condition_state
from los.deadlines.engine import _rules, applies, deadlines_of
from los.errors import ControlError, WorkflowError
from los.rules import determinations
from los.runtime import Runtime
from los.spec import implements
from los.workflow.gates import Blocker, GateResult, condition_blocker, determination_blockers, gate, result_of
from los.workflow.gates.valuation_copy import valuation_copy_assessment
from los.workflow.states import status_of
from los.workflow.terms import reconcile

CONDITION_RULES = (
    "DL-13",
    "DL-14",
    "DL-15",
    "DL-16",
    "DL-17",
    "DL-24",
    "DL-25",
    "DL-26",
    "DL-27",
    "DL-28",
    "DL-29",
    # DL-30 also covers the row "DL-30 score". AR-18 decides which of the two rows applies.
    "DL-30",
    # b03-deadlines-final-status: both duties must be complete before credit is extended.
    "DL-33",
    "DL-34",
)
APPLICANT_ROLES = ("applicant", "co_applicant", "borrower", "co_borrower")
NOT_AN_ENTITY = "sole_proprietorship"
DISBURSEMENT_STATES = ("consummated", "funded")
FLOOD_CONDITION = "DL-28"
DESIGNATED = "designated_loan"
CONTRIBUTED_CAPITAL_EXCLUSION = "contributed_capital"
Y = "Y"
BOOKED_FACTS = (
    ("gl_account_map", "G07_GL_ACCOUNT_MAP_MISSING", "general ledger account map"),
    ("call_report_category", "G07_CALL_REPORT_CATEGORY_MISSING", "Call Report category"),
    ("risk_weight", "G07_RISK_WEIGHT_MISSING", "risk weight"),
    ("cecl_segment", "G07_CECL_SEGMENT_MISSING", "CECL segment"),
)
YBS_FLAGS = ("ybs_young", "ybs_beginning", "ybs_small")


def fact_value(rt: Runtime, entity: str, entity_id: str, attribute: str) -> Any:
    """The current value of a fact, or `None` when the fact is absent."""
    fact = rt.store.get(entity, entity_id, attribute)
    return None if fact is None else fact.value


def _present(value: Any) -> bool:
    return value not in (None, "", [], {}, "Unknown")


def request_ids(rt: Runtime, application_id: str) -> list[str]:
    """The credit requests of an application, in ID order."""
    rows = rt.conn.execute("SELECT id FROM credit_request WHERE application_id = ? ORDER BY id", (application_id,))
    return [row["id"] for row in rows.fetchall()]


def links_of(rt: Runtime, credit_request_id: str) -> list[dict[str, str]]:
    """The collateral links of a credit request: `{"id": ..., "collateral_id": ...}`, in ID order."""
    rows = rt.conn.execute(
        "SELECT id, collateral_id FROM collateral_link WHERE credit_request_id = ? ORDER BY id", (credit_request_id,)
    )
    return [{"id": row["id"], "collateral_id": row["collateral_id"]} for row in rows.fetchall()]


def loan_request(rt: Runtime, loan_id: str) -> tuple[str, str] | None:
    """`(credit_request_id, application_id)` of a loan, or `None` when the loan does not exist."""
    row = rt.conn.execute(
        "SELECT l.credit_request_id AS request_id, c.application_id AS application_id FROM loan l"
        " JOIN credit_request c ON c.id = l.credit_request_id WHERE l.id = ?",
        (loan_id,),
    ).fetchone()
    return None if row is None else (row["request_id"], row["application_id"])


def _day(value: Any, default: date) -> date:
    if value is None:
        return default
    return value if isinstance(value, date) else date.fromisoformat(str(value))


# -- insurance (G-05 and G-06) --------------------------------------------------------------------


def _policies_of(rt: Runtime, collateral_id: str) -> list[str]:
    rows = rt.conn.execute("SELECT id FROM insurance_policy WHERE collateral_id = ? ORDER BY id", (collateral_id,))
    return [row["id"] for row in rows.fetchall()]


def _active_policy(rt: Runtime, policy_id: str, coverage_type: str, day: date) -> bool:
    """True when the policy is of the type and is in force on `day`. A policy with no type is a flood policy."""
    if (fact_value(rt, "insurance_policy", policy_id, "coverage_type") or "flood") != coverage_type:
        return False
    start = fact_value(rt, "insurance_policy", policy_id, "effective_date")
    end = fact_value(rt, "insurance_policy", policy_id, "expiry_date")
    return start is not None and end is not None and start <= day <= end


@implements("AR-16")
def _flood_coverage_blockers(rt: Runtime, links: list[dict[str, str]], day: date, gate_id: str) -> list[Blocker]:
    """One blocker for each designated loan link whose flood policies in force on `day` are short.

    The building coverage of the flood policies on the collateral must be at least the `required_coverage` of the
    current AR-16 determination of the link. A designated loan with no required amount blocks (DT-1).
    See the issue file `systest-s02-flood-coverage`.
    """
    code = f"{gate_id.replace('-', '')}_FLOOD_COVERAGE_SHORT"
    blockers: list[Blocker] = []
    for link in links:
        if determinations.effective_outcome(rt.conn, "AR-16", link["id"]) != DESIGNATED:
            continue
        collateral_id = link["collateral_id"]
        amounts = (
            fact_value(rt, "insurance_policy", policy_id, "building_coverage")
            for policy_id in _policies_of(rt, collateral_id)
            if _active_policy(rt, policy_id, "flood", day)
        )
        present = sum((amount for amount in amounts if amount is not None), Decimal("0.00"))
        required = determinations.current(rt.conn, "AR-16", link["id"]).details.get("required_coverage")
        if required and present >= Decimal(str(required)):
            continue
        blockers.append(
            Blocker(
                code,
                f"The flood insurance of the collateral '{collateral_id}' is short on {day.isoformat()}. "
                f"Required building coverage: {required or 'not decided'}. In force: {present:.2f}.",
                "AR-16",
            )
        )
    return blockers


# -- G-05 -----------------------------------------------------------------------------------------


def _indeterminate_blockers(rt: Runtime, application_id: str) -> list[Blocker]:
    """One blocker for each current determination of the application that is `indeterminate`."""
    subjects = [application_id]
    for credit_request_id in request_ids(rt, application_id):
        subjects.append(credit_request_id)
        for link in links_of(rt, credit_request_id):
            subjects.extend([link["id"], link["collateral_id"]])
    blockers: list[Blocker] = []
    for subject in dict.fromkeys(subjects):
        rows = rt.conn.execute(
            "SELECT DISTINCT rule_id FROM determination WHERE subject_id = ? AND superseded_at IS NULL"
            " ORDER BY rule_id",
            (subject,),
        ).fetchall()
        for row in rows:
            outcome = determinations.effective_outcome(rt.conn, row["rule_id"], subject)
            if determinations.is_blocking(outcome):
                blockers.append(
                    Blocker(
                        "G05_INDETERMINATE_DETERMINATION",
                        f"The determination {row['rule_id']} of '{subject}' is indeterminate. A fact is missing.",
                        row["rule_id"],
                    )
                )
    return blockers


def _duty_blocker(rt: Runtime, application_id: str, rule_id: str) -> Blocker | None:
    """`condition_blocker` for any deadline rule of the list, also a rule with a day count.

    A condition that `condition_state` calls `open` blocks also when its rows say that it passes. Thus the list
    of conditions and the gate agree.

    `condition_blocker` reads the deadline rows. With no row it asks `condition_state`, which knows only the
    rules with the method `condition` or `function`. For a rule with a day count and no row, the duty is open
    when the rule applies (an absent or `indeterminate` determination counts as applies, DT-1).
    """
    family = [r for r in _rules(rt) if r.spec_id == rule_id or r.spec_id.startswith(rule_id + " ")]
    has_row = any(d.deadline_rule_id == rule_id for d in deadlines_of(rt, application_id))
    is_condition = bool(family) and all(r.method in ("condition", "function") for r in family)
    # A rule with a second row ID ("DL-30 score") can be met with no row under its own ID. `condition_blocker`
    # reads only the own ID, so `condition_state`, which reads each row of the rule, decides here.
    if is_condition and not has_row and len(family) > 1 and condition_state(rt, application_id, rule_id) == "met":
        return None
    if has_row or not family or is_condition:
        found = condition_blocker(rt, application_id, rule_id)
        if found is None and is_condition and condition_state(rt, application_id, rule_id) == "open":
            text = f"The condition {rule_id} is not satisfied. No record of it is on file."
            found = Blocker(f"{rule_id}_NOT_MET", text, rule_id)
        return found
    if any(applies(rt, application_id, r) for r in family if r.spec_id == rule_id):
        return Blocker(
            f"{rule_id}_NOT_MET", f"The condition {rule_id} is not satisfied. No record of it is on file.", rule_id
        )
    return None


def _roles(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    return [str(item) for item in value] if isinstance(value, list) else []


def _party_blockers(rt: Runtime, application_id: str) -> list[Blocker]:
    blockers: list[Blocker] = []
    rows = rt.conn.execute(
        "SELECT id, party_id FROM application_party WHERE application_id = ? ORDER BY id", (application_id,)
    ).fetchall()
    applicants = [
        r for r in rows if set(_roles(fact_value(rt, "application_party", r["id"], "role"))) & set(APPLICANT_ROLES)
    ]
    if len(applicants) >= 2 and not _present(fact_value(rt, "application", application_id, "joint_intent_evidence")):
        blockers.append(
            Blocker(
                "G05_JOINT_INTENT_EVIDENCE_MISSING",
                "The application has two or more applicants. The evidence of joint intent is not on file.",
                "G-05",
            )
        )
    for row in applicants:
        party_kind = fact_value(rt, "party", row["party_id"], "party_kind")
        entity_type = fact_value(rt, "party", row["party_id"], "entity_type")
        if party_kind != "legal_entity" and (not _present(entity_type) or entity_type == NOT_AN_ENTITY):
            continue
        if not _present(fact_value(rt, "application_party", row["id"], "signing_authority_evidence")):
            blockers.append(
                Blocker(
                    "G05_SIGNING_AUTHORITY_MISSING",
                    f"The entity borrower '{row['party_id']}' has no evidence of signing authority.",
                    "G-05",
                )
            )
    return blockers


def _stock_blockers(rt: Runtime, credit_request_ids: list[str]) -> list[Blocker]:
    blockers: list[Blocker] = []
    for credit_request_id in credit_request_ids:
        rows = rt.conn.execute(
            "SELECT id FROM stock_purchase WHERE credit_request_id = ? ORDER BY id", (credit_request_id,)
        ).fetchall()
        for row in rows:
            if not _present(fact_value(rt, "stock_purchase", row["id"], "at_risk_disclosure_id")):
                blockers.append(
                    Blocker(
                        "G05_AT_RISK_DISCLOSURE_MISSING",
                        f"The stock purchase '{row['id']}' has no at-risk disclosure on file.",
                        "G-05",
                    )
                )
    return blockers


@implements("IC-3", "201")
def _terms_blockers(rt: Runtime, credit_request_ids: list[str], stage_a: str, stage_b: str, code: str, gate_id: str):
    """One blocker for each credit request whose two term sets differ or are missing (IC-3)."""
    blockers: list[Blocker] = []
    for credit_request_id in credit_request_ids:
        try:
            differences = reconcile(rt, credit_request_id, stage_a, stage_b)
        except WorkflowError as error:
            blockers.append(Blocker(f"{gate_id.replace('-', '')}_TERMS_MISSING", error.message, gate_id))
            continue
        if differences:
            text = "; ".join(f"{d.field}: {stage_a} {d.value_a}, {stage_b} {d.value_b}" for d in differences)
            blockers.append(
                Blocker(
                    code, f"The terms of '{credit_request_id}' differ between {stage_a} and {stage_b}: {text}.", gate_id
                )
            )
    return blockers


@gate("G-05")
@implements("G-05", "201")
def consummation_gate(rt: Runtime, application_id: str, **context: Any) -> GateResult:
    """Stop consummation until each condition of G-05 holds. `context["consummation_date"]` defaults to today."""
    blockers = _indeterminate_blockers(rt, application_id)
    consummation_date = _day(context.get("consummation_date"), rt.clock.today())
    ids = request_ids(rt, application_id)
    waiting = [r for r in _rules(rt) if r.spec_id in ("DL-02", "DL-05")]
    recorded_waits = {
        d.deadline_rule_id
        for d in deadlines_of(rt, application_id)
        if d.status in ("open", "met", "waived") and d.due_at is not None
    }
    for rule in waiting:
        if applies(rt, application_id, rule) and rule.spec_id not in recorded_waits:
            blockers.append(
                Blocker(f"{rule.spec_id}_NOT_MET", f"The event for {rule.spec_id} is not on file.", rule.spec_id)
            )
    earliest = max(
        (
            d.due_at
            for d in deadlines_of(rt, application_id)
            if d.deadline_rule_id not in ("DL-14 waiting", "DL-16 waiting")
            and d.status in ("open", "met")
            and d.cls == "M"
            and d.due_at is not None
            and any(r.spec_id == d.deadline_rule_id and r.method == "not_before" for r in _rules(rt))
        ),
        default=None,
    )
    for spec_id, hpml in (("DL-14", False), ("DL-16", True)):
        rule = next((r for r in _rules(rt) if r.spec_id == spec_id), None)
        if rule and applies(rt, application_id, rule):
            valid, reason, copy_wait = valuation_copy_assessment(rt, application_id, consummation_date, hpml=hpml)
            if copy_wait is not None:
                earliest = max(earliest, copy_wait) if earliest else copy_wait
                if hpml:
                    blockers.append(Blocker(f"{spec_id}_NOT_MET", reason, spec_id))
            elif not valid:
                blockers.append(Blocker(f"{spec_id}_NOT_MET", reason, spec_id))
    if earliest is not None and consummation_date < earliest:
        blockers.append(
            Blocker(
                "G05_BEFORE_EARLIEST_CONSUMMATION_DATE",
                f"Consummation on {consummation_date.isoformat()} is before the earliest date {earliest.isoformat()}.",
                "DL-R2",
            )
        )
    for rule_id in CONDITION_RULES:
        if rule_id in ("DL-14", "DL-16"):
            continue
        found = _duty_blocker(rt, application_id, rule_id)
        if found is not None:
            blockers.append(found)
    links = [link for credit_request_id in ids for link in links_of(rt, credit_request_id)]
    blockers.extend(_flood_coverage_blockers(rt, links, consummation_date, "G-05"))
    blockers.extend(_stock_blockers(rt, ids))
    blockers.extend(_party_blockers(rt, application_id))
    blockers.extend(_terms_blockers(rt, ids, "approved", "executed", "G05_TERMS_DIFFER", "G-05"))
    return result_of(blockers)


# -- G-06 -----------------------------------------------------------------------------------------


def _insurance_blockers(rt: Runtime, application_id: str, links: list[dict[str, str]]):
    blockers: list[Blocker] = []
    for link in links:
        collateral_id = link["collateral_id"]
        policies = _policies_of(rt, collateral_id)
        today = rt.clock.today()
        found = determination_blockers(rt, link["id"], ["AR-16"])
        blockers.extend(found)
        if not found and determinations.effective_outcome(rt.conn, "AR-16", link["id"]) == DESIGNATED:
            unmet = condition_blocker(rt, application_id, FLOOD_CONDITION)
            if unmet is not None or not any(_active_policy(rt, policy_id, "flood", today) for policy_id in policies):
                blockers.append(
                    Blocker(
                        "G06_FLOOD_POLICY_NOT_IN_FORCE",
                        f"The collateral '{collateral_id}' has no evidence of flood insurance in force.",
                        FLOOD_CONDITION,
                    )
                )
        has_structure = fact_value(rt, "collateral", collateral_id, "has_structure") == Y or (
            rt.conn.execute("SELECT 1 FROM structure WHERE collateral_id = ?", (collateral_id,)).fetchone() is not None
        )
        if not has_structure:
            continue
        if not any(_active_policy(rt, policy_id, "hazard", today) for policy_id in policies):
            blockers.append(
                Blocker(
                    "G06_HAZARD_INSURANCE_MISSING",
                    f"The collateral '{collateral_id}' has a structure and no hazard insurance in force.",
                    "G-06",
                )
            )
    return blockers


def _capital_blockers(rt: Runtime, disbursement_id: str, credit_request_id: str) -> list[Blocker]:
    found = determination_blockers(rt, credit_request_id, ["AR-19"])
    if found:
        return found
    current = determinations.current(rt.conn, "AR-19", credit_request_id)
    named = (
        determinations.effective_outcome(rt.conn, "AR-19", credit_request_id) == "not_hvcre"
        and current is not None
        and current.details.get("exclusion") == CONTRIBUTED_CAPITAL_EXCLUSION
    )
    nominal = fact_value(rt, "disbursement", disbursement_id, "nominal") is True
    verified = fact_value(rt, "credit_request", credit_request_id, "contribution_before_first_advance") == Y
    if named and not nominal and not verified:
        return [
            Blocker(
                "G06_CONTRIBUTED_CAPITAL_NOT_VERIFIED",
                "The HVCRE exclusion relies on contributed capital. It is not verified before this advance.",
                "AR-19",
            )
        ]
    return []


def _duty_blockers(rt: Runtime, application_id: str, disbursement_id: str, releaser: str | None) -> list[Blocker]:
    authorizer = fact_value(rt, "disbursement", disbursement_id, "authorized_by")
    blockers: list[Blocker] = []
    if not _present(authorizer):
        blockers.append(Blocker("G06_NOT_AUTHORIZED", "The disbursement is not authorized.", "203"))
    if not releaser:
        return blockers
    # The disbursement record requires two different users, even with an IC-2 control on file.
    # See f04-review-workflow-disbursement-separation.
    if authorizer == releaser:
        blockers.append(Blocker("G06_AUTHORIZER_IS_RELEASER", "The disbursement authorizer cannot release it.", "203"))
    payee = rt.store.get("disbursement", disbursement_id, "payee")
    try:
        check_duty_pair(rt, application_id, CHANGE_PAYEE_VS_RELEASE, [payee.collected_by] if payee else [], releaser)
    except ControlError as error:
        blockers.append(Blocker("G06_PAYEE_CHANGER_IS_RELEASER", error.message, "203"))
    return blockers


@gate("G-06")
@implements("G-06", "203")
def disbursement_gate(rt: Runtime, application_id: str, *, disbursement_id: str, **context: Any) -> GateResult:
    """Stop a release until each condition of G-06 holds. `context["released_by"]` names the releaser."""
    row = rt.conn.execute(
        "SELECT d.loan_id AS loan_id FROM disbursement d WHERE d.id = ?", (disbursement_id,)
    ).fetchone()
    found = None if row is None else loan_request(rt, row["loan_id"])
    if found is None or found[1] != application_id:
        return result_of(
            [
                Blocker(
                    "G06_DISBURSEMENT_UNKNOWN",
                    f"The disbursement '{disbursement_id}' is not a disbursement of '{application_id}'.",
                    "G-06",
                )
            ]
        )
    credit_request_id = found[0]
    blockers: list[Blocker] = []
    status = status_of(rt, application_id)
    if status not in DISBURSEMENT_STATES:
        blockers.append(
            Blocker("G06_STATUS", f"The application is '{status}'. A release needs 'consummated' or 'funded'.", "G-06")
        )
    links = links_of(rt, credit_request_id)
    for link in links:
        if fact_value(rt, "collateral_link", link["id"], "lien_position_confirmed") is not True:
            blockers.append(
                Blocker(
                    "G06_LIEN_POSITION_NOT_CONFIRMED",
                    f"The lien position of the collateral link '{link['id']}' is not confirmed.",
                    "G-06",
                )
            )
    blockers.extend(_insurance_blockers(rt, application_id, links))
    blockers.extend(_flood_coverage_blockers(rt, links, rt.clock.today(), "G-06"))
    blockers.extend(_capital_blockers(rt, disbursement_id, credit_request_id))
    payee = fact_value(rt, "disbursement", disbursement_id, "payee")
    if not _present(payee) or not _present(fact_value(rt, "disbursement", disbursement_id, "payee_verification")):
        blockers.append(Blocker("G06_PAYEE_NOT_VERIFIED", "The payee is not verified.", "203"))
    releaser = context.get("released_by") or fact_value(rt, "disbursement", disbursement_id, "released_by")
    blockers.extend(_duty_blockers(rt, application_id, disbursement_id, releaser))
    return result_of(blockers)


# -- G-07 -----------------------------------------------------------------------------------------


@gate("G-07")
@implements("G-07", "202")
def booking_gate(rt: Runtime, application_id: str, *, loan_id: str, **context: Any) -> GateResult:
    """Stop booking until the booked terms equal the executed terms and the booking facts are set."""
    found = loan_request(rt, loan_id)
    if found is None or found[1] != application_id:
        return result_of(
            [Blocker("G07_LOAN_UNKNOWN", f"The loan '{loan_id}' is not a loan of '{application_id}'.", "G-07")]
        )
    blockers = _terms_blockers(rt, [found[0]], "approved", "executed", "G07_TERMS_DIFFER", "G-07")
    blockers.extend(_terms_blockers(rt, [found[0]], "executed", "booked", "G07_TERMS_DIFFER", "G-07"))
    for attribute, code, label in BOOKED_FACTS:
        if not _present(fact_value(rt, "loan", loan_id, attribute)):
            blockers.append(Blocker(code, f"The {label} of the loan '{loan_id}' is not set.", "G-07"))
    # AR-14 `not_applicable` (a consumer loan) has no flags. An absent or `indeterminate` result still needs them.
    ybs_applies = determinations.effective_outcome(rt.conn, "AR-14", found[0]) != "not_applicable"
    missing = [name for name in YBS_FLAGS if ybs_applies and fact_value(rt, "loan", loan_id, name) is None]
    if missing:
        blockers.append(Blocker("G07_YBS_FLAGS_MISSING", f"The YBS flags are not set: {', '.join(missing)}.", "G-07"))
    if rt.conn.execute("SELECT 1 FROM origination_snapshot WHERE loan_id = ?", (loan_id,)).fetchone() is not None:
        blockers.append(
            Blocker("G07_SNAPSHOT_EXISTS", f"The origination snapshot of '{loan_id}' is written already.", "G-07")
        )
    return result_of(blockers)

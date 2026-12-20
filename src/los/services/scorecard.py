"""The scorecard: a recommendation for a small loan. It does not decide.

Specification Part II section 3.11 and requirement 023. Decisions D-4 and P-15: the institution scores small
loans. A user with delegated authority records each decision (IC-1). `recommend` is a pure function.
`evaluate` reads the file of one application and calls it. Nothing here writes.

The amount that counts against the limit is the total of all credit requests of the application, so that a
large loan in parts is not scored (issue `d04-scorecard`).
"""

from __future__ import annotations

import csv
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any

from los.errors import FactError
from los.runtime import Runtime
from los.services import credit_bureau
from los.spec import implements

APPROVE = "approve"
REFER = "refer"
DECLINE = "decline"
NOT_SCORED = "not_scored"
REASONS_FILE = "scorecard_reasons.csv"
INDIVIDUAL = "individual"
PRIMARY = "primary"
BORROWER_ROLES = {"applicant", "co_applicant", "borrower", "co_borrower"}
AMOUNT_FACTS = ("requested_amount", "approved_amount")


@dataclass(frozen=True)
class Limits:
    """The parameters of the scorecard."""

    enabled: bool
    max_amount: Decimal
    approve_min_score: int
    refer_min_score: int


@dataclass(frozen=True)
class Borrower:
    """One borrower, with the score that the scorecard reads. `score` is `None` when there is none."""

    party_id: str
    individual: bool
    score: int | None
    credit_report_id: str | None = None
    key_factors: tuple[str, ...] = ()
    credit_score_id: str | None = None


@dataclass(frozen=True)
class Recommendation:
    """`result` is `approve`, `refer`, `decline` or `not_scored`. `deciding` has the lowest score."""

    result: str
    reason: str
    deciding: Borrower | None = None


@dataclass(frozen=True)
class Evaluation:
    """The recommendation for one application, with each input that the scorecard read."""

    recommendation: Recommendation
    amount: Decimal | None
    borrowers: tuple[Borrower, ...]
    limits: Limits | None
    denial_reasons: tuple[str, ...]


def recommend(amount: Decimal | None, borrowers: Sequence[Borrower], limits: Limits | None) -> Recommendation:
    """Give the recommendation. The lowest score of the borrowers decides."""

    def not_scored(reason: str) -> Recommendation:
        return Recommendation(NOT_SCORED, reason)

    if limits is None or not limits.enabled:
        return not_scored("The institution does not use the scorecard now.")
    if amount is None:
        return not_scored("A credit request has no amount on file.")
    if amount > limits.max_amount:
        return not_scored(f"The amount {amount} is more than the scorecard limit {limits.max_amount}.")
    if not borrowers:
        return not_scored("The application has no borrower.")
    if not all(borrower.individual for borrower in borrowers):
        return not_scored("A borrower is not an individual.")
    if any(borrower.score is None for borrower in borrowers):
        return not_scored("A borrower has no credit score of the scorecard model.")
    lowest = min(borrowers, key=lambda borrower: borrower.score)
    if lowest.score >= limits.approve_min_score:
        result, text = APPROVE, f"is {limits.approve_min_score} or more"
    elif lowest.score >= limits.refer_min_score:
        result, text = REFER, f"is from {limits.refer_min_score} to {limits.approve_min_score - 1}"
    else:
        result, text = DECLINE, f"is less than {limits.refer_min_score}"
    return Recommendation(result, f"The lowest score, {lowest.score}, {text}.", lowest)


@implements("023")
def denial_reasons(key_factors: Iterable[str], reference_dir: str | Path) -> list[str]:
    """Give the `DenialReason` codes of the stored key factors, in their order.

    A factor that the bureau of the demonstration did not make has no code. A code is given once.
    """
    with (Path(reference_dir) / REASONS_FILE).open(encoding="utf-8", newline="") as handle:
        by_factor = {row["factor_code"]: row["denial_reason"] for row in csv.DictReader(handle)}
    codes = {factor.text: factor.code for factor in credit_bureau.load_factors(reference_dir)}
    from los.denial_reasons import REASONS

    found = []
    for text in key_factors:
        factor = codes.get(text, "")
        code = by_factor.get(factor)
        mapped = REASONS.get(code) if code else None
        if mapped is not None and mapped.factor_code == factor:
            found.append(code)
    return list(dict.fromkeys(found))


def _parameter(rt: Runtime, name: str) -> Any:
    found = rt.params.get(name, rt.clock.today())
    return None if found is None else found[0]


def read_limits(rt: Runtime) -> Limits | None:
    """The parameters in effect today, or `None` when one has no value."""
    names = ("scorecard_enabled", "scorecard_max_amount", "scorecard_approve_min_score", "scorecard_refer_min_score")
    values = [_parameter(rt, name) for name in names]
    return None if any(value is None for value in values) else Limits(*values)


def _value(rt: Runtime, entity: str, entity_id: str, attribute: str) -> Any:
    fact = rt.store.get(entity, entity_id, attribute)
    return None if fact is None else fact.value


def _amount(rt: Runtime, application_id: str, amounts: Mapping[str, Decimal]) -> Decimal | None:
    """The total of the largest known amount of each credit request, or `None` when one has no amount."""
    rows = rt.conn.execute("SELECT id FROM credit_request WHERE application_id = ? ORDER BY rowid", (application_id,))
    totals: list[Decimal] = []
    for row in rows.fetchall():
        known = [_value(rt, "credit_request", row["id"], name) for name in AMOUNT_FACTS]
        known = [value for value in (*known, amounts.get(row["id"])) if isinstance(value, Decimal)]
        if not known:
            return None
        totals.append(max(known))
    return sum(totals, Decimal(0)) if totals else None


def _borrower(rt: Runtime, party_id: str) -> Borrower:
    """The score of the latest report of the party that has a score of the scorecard model.

    A report with two such scores gives the lowest one.
    """
    individual = _value(rt, "party", party_id, "party_kind") == INDIVIDUAL
    try:
        model = (
            credit_bureau._parameter(rt, "credit_bureau_score_name"),
            credit_bureau._parameter(rt, "credit_bureau_score_version"),
        )
    except FactError:
        return Borrower(party_id, individual, None)
    reports = rt.conn.execute("SELECT id FROM credit_report WHERE party_id = ? ORDER BY rowid", (party_id,))
    best: tuple[tuple[bool, str, int], Borrower] | None = None
    for position, report in enumerate(reports.fetchall()):
        scores = []
        for row in rt.conn.execute(
            "SELECT id FROM credit_score WHERE credit_report_id = ? ORDER BY rowid", (report["id"],)
        ).fetchall():
            facts = {name: fact.value for name, fact in rt.store.current("credit_score", row["id"]).items()}
            score = facts.get("score")
            if (facts.get("model_name"), facts.get("model_version")) == model and type(score) is int:
                factors = facts.get("key_factors") or []
                factors = factors if isinstance(factors, list) else [factors]
                scores.append((score, tuple(str(item) for item in factors), row["id"]))
        if not scores:
            continue
        pulled_at = _value(rt, "credit_report", report["id"], "pulled_at")
        key = (pulled_at is not None, "" if pulled_at is None else pulled_at.isoformat(), position)
        if best is None or key > best[0]:
            score, factors, score_id = min(scores, key=lambda item: item[0])
            best = (key, Borrower(party_id, individual, score, report["id"], factors, score_id))
    return best[1] if best is not None else Borrower(party_id, individual, None)


def _borrowers(rt: Runtime, application_id: str) -> tuple[Borrower, ...]:
    """Each party with a borrower role or with a primary liability."""
    links = rt.conn.execute(
        "SELECT id, party_id FROM application_party WHERE application_id = ? ORDER BY rowid", (application_id,)
    ).fetchall()
    parties = [
        link["party_id"]
        for link in links
        if _value(rt, "application_party", link["id"], "role") in BORROWER_ROLES
        or _value(rt, "application_party", link["id"], "liability") == PRIMARY
    ]
    return tuple(_borrower(rt, party_id) for party_id in dict.fromkeys(parties))


def evaluate(rt: Runtime, application_id: str, *, amounts: Mapping[str, Decimal] | None = None) -> Evaluation:
    """Read the application and give the recommendation. `amounts` are larger amounts that a decision would set."""
    limits = read_limits(rt)
    amount = _amount(rt, application_id, amounts or {})
    borrowers = _borrowers(rt, application_id)
    found = recommend(amount, borrowers, limits)
    reasons: list[str] = []
    if found.result == DECLINE:
        reasons = denial_reasons(found.deciding.key_factors, rt.reference_dir)
    return Evaluation(found, amount, borrowers, limits, tuple(reasons))

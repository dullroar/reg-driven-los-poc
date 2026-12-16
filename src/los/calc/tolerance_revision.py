"""Apply evidenced charge-specific changed-settlement revisions.

Callers must authenticate each disclosure and document before constructing a
Revision. This helper does not accept a caller's statement that a revision is valid.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from los.calendars import BD_G, BD_P, Calendars, add_days


@dataclass(frozen=True)
class ConstructionEvidence:
    """Authenticated original disclosure and construction facts; never inferred."""

    original_on: date
    expected_settlement_on: date
    initial_construction: bool
    original_reservation: bool
    permit_issued_on: date | None


@dataclass(frozen=True)
class Revision:
    reason: str
    information_on: date
    provided_on: date
    received_on: date
    disclosure_kind: str
    increases: dict[str, Decimal]
    disclosed: dict[str, Decimal]
    evidence_document_id: str
    construction: ConstructionEvidence | None = None


def revised_baseline(
    initial: dict[str, tuple[str, Decimal]],
    revisions: list[Revision],
    *,
    consummation: date,
    first_cd: date | None,
    calendars: Calendars,
    clock: Callable[[str, date, int], int | None] | None = None,
    aggregate_threshold: Callable[[date], Decimal | None] | None = None,
    construction_limits: Callable[[date], tuple[int, int] | None] | None = None,
) -> dict[str, Decimal]:
    """Apply only a change shown to affect a charge and timely disclosed.

    Only documented changed-settlement, changed-eligibility and consumer-requested
    reasons are implemented. Unrecognized reasons cannot authorize resets. Each
    amount in `disclosed` must come from the linked authenticated communication;
    `increases` must come from causal evidence.
    """
    result = {key: amount for key, (_, amount) in initial.items()}
    pending: dict[str, Decimal] = {}
    group_reference = sum(
        (amount for bucket, amount in initial.values() if bucket == "ten_percent_aggregate"), Decimal(0)
    )
    for revision in sorted(revisions, key=lambda item: (item.information_on, item.provided_on)):
        if (
            revision.reason
            not in {
                "changed_settlement",
                "consumer_requested",
                "changed_eligibility",
                "expiration",
                "rate_lock",
                "construction_delay",
            }
            or not revision.evidence_document_id
            or revision.disclosure_kind not in {"LE", "CD"}
            or revision.information_on > revision.provided_on
            or revision.received_on < revision.provided_on
            or revision.provided_on > consummation
            or not revision.increases
            or any(
                key not in initial
                or not isinstance(value, Decimal)
                or not value.is_finite()
                or value == 0
                or (value < 0 and revision.reason != "rate_lock")
                for key, value in revision.increases.items()
            )
        ):
            continue
        if revision.reason == "construction_delay":
            evidence = revision.construction
            if (
                evidence is None
                or evidence.initial_construction is not True
                or evidence.original_reservation is not True
            ):
                continue
            limits = construction_limits(revision.information_on) if construction_limits else (60, 60)
            if limits is None:
                raise ValueError("dated construction revision policy needs review")
            expected_days, prior_days = limits
            if (
                evidence.expected_settlement_on <= evidence.original_on + timedelta(days=expected_days)
                or revision.provided_on >= consummation - timedelta(days=prior_days)
                or (evidence.permit_issued_on is not None and evidence.permit_issued_on <= evidence.original_on)
            ):
                continue
        info_days = clock("DL-04", revision.information_on, 3) if clock else 3
        receipt_days = (
            clock("DL-04 receipt", revision.received_on, 4) if clock and revision.disclosure_kind == "LE" else 4
        )
        if info_days is None or receipt_days is None:
            raise ValueError("dated revision timing policy needs review")
        timely = revision.provided_on <= add_days(revision.information_on, info_days, BD_G, calendars) and (
            revision.disclosure_kind != "LE"
            or (
                (first_cd is None or revision.provided_on < first_cd)
                and add_days(revision.received_on, receipt_days, BD_P, calendars) <= consummation
            )
        )
        for key, value in revision.increases.items():
            bucket = initial[key][0]
            if bucket == "zero":
                if timely and result[key] + value >= 0 and revision.disclosed.get(key) == result[key] + value:
                    result[key] += value
            elif bucket == "ten_percent_aggregate" and value > 0:
                if revision.reason != "changed_settlement":
                    if timely and revision.disclosed.get(key) == result[key] + value:
                        result[key] += value
                        group_reference += value
                else:
                    pending[key] = pending.get(key, Decimal(0)) + value
        threshold = aggregate_threshold(revision.information_on) if aggregate_threshold and pending else Decimal("0.10")
        if threshold is None:
            raise ValueError("dated aggregate revision policy needs review")
        if group_reference and sum(pending.values(), Decimal(0)) > group_reference * threshold:
            if timely and all(revision.disclosed.get(key) == result[key] + value for key, value in pending.items()):
                for key, value in pending.items():
                    result[key] += value
                group_reference = sum(
                    (result[key] for key, (bucket, _) in initial.items() if bucket == "ten_percent_aggregate"),
                    Decimal(0),
                )
            # A missed disclosure cannot be cured by a later arbitrary notice.
            pending = {}
    return result


@dataclass(frozen=True)
class CreditDisclosure:
    """Credit amounts captured from one authenticated, request-specific notice."""

    communication_id: str
    specific: Decimal
    general: Decimal


def credit_revision_baseline(
    original: CreditDisclosure | None,
    revised: CreditDisclosure | None,
    *,
    cause_document: str,
    reason: str,
    information_on: date,
    provided_on: date,
    received_on: date,
    disclosure_kind: str,
    consummation: date,
    first_cd: date | None,
    calendars: Calendars,
    clock: Callable[[str, date, int], int | None] | None = None,
) -> Decimal | None:
    """Return the baseline only when both actual disclosed credit totals are known.

    The caller authenticates the disclosures and their request scope, the lock act,
    and the causal document before using this calculator.
    """
    if original is None or revised is None or not original.communication_id or not revised.communication_id:
        return None
    if not cause_document or reason != "rate_lock":
        return None
    values = (original.specific, original.general, revised.specific, revised.general)
    if any(not isinstance(value, Decimal) or not value.is_finite() or value < 0 for value in values):
        return None
    before = original.specific + original.general
    after = revised.specific + revised.general
    difference = abs(before - after)
    if difference == 0:
        return before
    revision = Revision(
        reason,
        information_on,
        provided_on,
        received_on,
        disclosure_kind,
        {"credit": difference},
        {"credit": difference},
        cause_document,
    )
    applied = revised_baseline(
        {"credit": ("zero", Decimal(0))},
        [revision],
        consummation=consummation,
        first_cd=first_cd,
        calendars=calendars,
        clock=clock,
    )
    return after if applied["credit"] == difference else before

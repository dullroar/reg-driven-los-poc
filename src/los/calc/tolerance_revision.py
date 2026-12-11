"""Apply evidenced charge-specific changed-settlement revisions.

Callers must authenticate each disclosure and document before constructing a
Revision. This helper does not accept a caller's statement that a revision is valid.
"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from los.calendars import BD_G, BD_P, Calendars, add_days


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


def revised_baseline(
    initial: dict[str, tuple[str, Decimal]],
    revisions: list[Revision],
    *,
    consummation: date,
    first_cd: date | None,
    calendars: Calendars,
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
            revision.reason not in {"changed_settlement", "consumer_requested", "changed_eligibility"}
            or not revision.evidence_document_id
            or revision.disclosure_kind not in {"LE", "CD"}
            or revision.information_on > revision.provided_on
            or revision.received_on < revision.provided_on
            or revision.provided_on > consummation
            or not revision.increases
            or any(
                key not in initial or not isinstance(value, Decimal) or not value.is_finite() or value <= 0
                for key, value in revision.increases.items()
            )
        ):
            continue
        timely = revision.provided_on <= add_days(revision.information_on, 3, BD_G, calendars) and (
            revision.disclosure_kind != "LE"
            or (
                (first_cd is None or revision.provided_on < first_cd)
                and add_days(revision.received_on, 4, BD_P, calendars) <= consummation
            )
        )
        for key, value in revision.increases.items():
            bucket = initial[key][0]
            if bucket == "zero":
                if timely and revision.disclosed.get(key) == result[key] + value:
                    result[key] += value
            elif bucket == "ten_percent_aggregate":
                if revision.reason != "changed_settlement":
                    if timely and revision.disclosed.get(key) == result[key] + value:
                        result[key] += value
                        group_reference += value
                else:
                    pending[key] = pending.get(key, Decimal(0)) + value
        if group_reference and sum(pending.values(), Decimal(0)) > group_reference * Decimal("0.10"):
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

"""Internal controls: separation of duties (specification section 10, IC-2, CD-2, 200).

Four pairs of duties must not fall to one user. The system refuses the second duty when the same user did
the first one, unless a compensating control exists for the application and the pair. A compensating control
needs an approver who is neither of the two users.

    from los.controls import check_duty_pair, who_entered
    check_duty_pair(rt, application_id, "enter_facts_vs_approve", first_users, second_user)
"""

from __future__ import annotations

from collections.abc import Iterable

from los.db.connection import transaction
from los.errors import ControlError
from los.runtime import Runtime
from los.spec import implements
from los.types import new_id

ENTER_FACTS_VS_APPROVE = "enter_facts_vs_approve"
ORDER_VALUATION_VS_DECIDE = "order_valuation_vs_decide"
AUTHORIZE_VS_RELEASE = "authorize_vs_release"
CHANGE_PAYEE_VS_RELEASE = "change_payee_vs_release"

DUTY_PAIRS: tuple[str, ...] = (
    ENTER_FACTS_VS_APPROVE,
    ORDER_VALUATION_VS_DECIDE,
    AUTHORIZE_VS_RELEASE,
    CHANGE_PAYEE_VS_RELEASE,
)


@implements("IC-2", "CD-2", "200")
def who_entered(
    rt: Runtime, entity: str, entity_ids: Iterable[str], attributes: Iterable[str] | None = None
) -> set[str]:
    """Return the users that collected or changed a fact of the given rows (`collected_by`, `changed_by`).

    All versions count, also the closed ones. With `attributes`, only those attributes count.
    """
    ids = list(entity_ids)
    if not ids:
        return set()
    sql = f"SELECT collected_by, changed_by FROM fact WHERE entity = ? AND entity_id IN ({','.join('?' * len(ids))})"
    args: list[str] = [entity, *ids]
    if attributes is not None:
        names = list(attributes)
        if not names:
            return set()
        sql += f" AND attribute IN ({','.join('?' * len(names))})"
        args.extend(names)
    users: set[str] = set()
    for row in rt.conn.execute(sql, args).fetchall():
        users.add(row["collected_by"])
        if row["changed_by"]:
            users.add(row["changed_by"])
    return users


def _check_pair_name(pair: str) -> None:
    if pair not in DUTY_PAIRS:
        raise ControlError(f"The duty pair '{pair}' is not known. The pairs are: {', '.join(DUTY_PAIRS)}.")


def has_compensating_control(
    rt: Runtime, application_id: str, pair: str, *, duty_users: set[str] | frozenset[str] = frozenset()
) -> bool:
    """True when an independent user approved a control for the application and pair."""
    rows = rt.conn.execute(
        "SELECT approved_by FROM compensating_control WHERE application_id = ? AND duty_pair = ?",
        (application_id, pair),
    )
    return any(row["approved_by"] not in duty_users for row in rows)


@implements("IC-2", "CD-2", "200")
def check_duty_pair(rt: Runtime, application_id: str, pair: str, first_users: Iterable[str], second_user: str) -> None:
    """Refuse the second duty when the second user is one of the first users.

    Raise `ControlError` unless a `compensating_control` row exists for the application and the pair.
    """
    _check_pair_name(pair)
    users = set(first_users)
    if second_user in users and not has_compensating_control(rt, application_id, pair, duty_users=users):
        raise ControlError(
            f"The user '{second_user}' did both duties of the pair '{pair}'. "
            "A compensating control, approved by another user, is needed first.",
            spec_ids=("IC-2", "CD-2", "200"),
        )


@implements("IC-2", "CD-2", "200", "214")
def record_compensating_control(
    rt: Runtime,
    application_id: str,
    pair: str,
    *,
    reason: str,
    approved_by: str,
    first_users: Iterable[str],
    second_user: str,
) -> str:
    """Record a compensating control. Return its ID. The approver is neither of the two users."""
    _check_pair_name(pair)
    if not reason.strip():
        raise ControlError("A compensating control needs a reason.", spec_ids=("IC-2",))
    if not approved_by:
        raise ControlError("A compensating control needs an approver.", spec_ids=("IC-2",))
    if approved_by == second_user or approved_by in set(first_users):
        raise ControlError(
            "The approver of a compensating control must not be one of the two users of the pair.",
            spec_ids=("IC-2", "200"),
        )
    if rt.conn.execute("SELECT 1 FROM app_user WHERE user_id = ?", (approved_by,)).fetchone() is None:
        raise ControlError(f"The approver '{approved_by}' is not a known user.", spec_ids=("IC-2",))
    if rt.conn.execute("SELECT 1 FROM application WHERE id = ?", (application_id,)).fetchone() is None:
        raise ControlError(f"The application '{application_id}' does not exist.")
    control_id = new_id()
    with transaction(rt.conn):
        rt.conn.execute(
            "INSERT INTO compensating_control (control_id, application_id, duty_pair, reason, approved_by,"
            " approved_at) VALUES (?, ?, ?, ?, ?, ?)",
            (control_id, application_id, pair, reason.strip(), approved_by, rt.clock.now().isoformat()),
        )
    return control_id


def checked_dated_policy(rt, key, day, *, selector, expected):
    """Allow a verified pre-adoption history or the supported active policy."""
    from los.rules.sources import DatabaseSource
    from los.suite_data import read_los_policy_adoption

    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    state = source.binding_status()
    if state == "legacy":
        return True
    if state != "matched":
        return False
    selected = read_los_policy_adoption(rt.conn, key, day, unit="none", selector=selector, value_type="text")
    if selected.bundle_id != source.matched_release():
        return False
    if selected.status == "before_adoption":
        return True
    row = selected.selected
    return bool(
        selected.status == "active"
        and row is not None
        and row.bundle_id == selected.bundle_id
        and row.value == expected
    )

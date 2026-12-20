"""Explicit planned simultaneous-loan cost allocations and their immutable evidence."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any, Literal

from los.calc.eir import allocate
from los.db.connection import transaction
from los.errors import FactError
from los.rules.sources import DatabaseSource
from los.runtime import Runtime
from los.types import new_id


@dataclass(frozen=True)
class CostShare:
    group_id: str
    cost_id: str
    kind: Literal["stock", "origination"]
    amount: Decimal
    policy_version_id: int
    source_reference: str


@dataclass(frozen=True)
class GroupShares:
    status: Literal["not_grouped", "resolved", "review"]
    shares: tuple[CostShare, ...] = ()
    reason: str = ""
    group_id: str | None = None


def _text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise FactError(f"{name}: provide evidence.")
    return value.strip()


def _amount(value: Any) -> Decimal:
    if not isinstance(value, (str, Decimal)):
        raise FactError("Cost amounts must be decimal money text.")
    try:
        amount = Decimal(value)
        if (
            not amount.is_finite()
            or amount < 0
            or amount.as_tuple().exponent < -2
            or amount > Decimal("9999999999999999.99")
        ):
            raise ValueError
        return amount.quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        raise FactError("Cost amounts must be nonnegative whole cents.") from None


def _allocation_policy(rt: Runtime) -> tuple[Any, int] | None:
    day = rt.clock.today()
    policy = rt.params.get("eir_allocation_method", day)
    if policy is None:
        return None
    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    binding = source.binding_status()
    if binding == "legacy":
        return policy
    if binding != "matched":
        return None
    released = source.setting(
        "policy.native.eir_allocation_method", day, unit="none", selector="effective_date", value_type="text"
    )
    return policy if released is not None and released.value == policy[0] else None


def d22_policy(rt: Runtime, day: date) -> str:
    """Return the dated D22 decision without inventing prior holdings."""
    from los.suite_data import read_los_policy_adoption

    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    if source.binding_status() == "legacy":
        return "legacy"
    if source.binding_status() != "matched":
        return "review"
    expected = {
        "lender.d22.direct_cost_allocation": "direct per loan",
        "lender.d22.old_new_stock": "record separately",
        "lender.d22.cent_reconciliation": "reconcile cents before issue",
        "lender.d22.missing_holdings_review": "review missing prior holdings",
        "lender.d22.zero_purchase_not_no_holdings": (
            "No new stock purchase does not establish no prior holdings or risk disclosure."
        ),
    }
    rows = [
        read_los_policy_adoption(rt.conn, key, day, unit="none", selector="event_date", value_type="text")
        for key in expected
    ]
    if all(row.status == "before_adoption" and row.bundle_id == source.matched_release() for row in rows):
        return "legacy"
    if all(
        row.status == "active"
        and row.selected is not None
        and row.selected.bundle_id == source.matched_release()
        and row.selected.value == value
        for row, value in zip(rows, expected.values(), strict=True)
    ):
        return "active"
    return "review"


def _principal(rt: Runtime, request_id: str):
    facts = rt.store.current("credit_request", request_id)
    for attribute in ("note_amount", "approved_amount", "requested_amount"):
        if attribute in facts:
            fact = facts[attribute]
            amount = _amount(str(fact.value))
            if amount <= 0:
                raise FactError("Every group member needs a positive principal.")
            return fact.fact_id, amount
    raise FactError("Every group member needs a recorded principal.")


def _active(rt: Runtime, application_id: str) -> list[Any]:
    return rt.conn.execute(
        "SELECT g.* FROM eir_closing_group g WHERE g.application_id = ? AND NOT EXISTS "
        "(SELECT 1 FROM eir_closing_group newer WHERE newer.replaces_group_id = g.group_id) ORDER BY g.rowid",
        (application_id,),
    ).fetchall()


def _borrower_versions(rt: Runtime, application_id: str, party_id: str) -> dict[str, Any] | None:
    links = rt.conn.execute(
        "SELECT id FROM application_party WHERE application_id = ? AND party_id = ? ORDER BY rowid",
        (application_id, party_id),
    ).fetchall()
    for link in links:
        role = rt.store.get("application_party", link["id"], "role")
        signs = rt.store.get("application_party", link["id"], "signs_note")
        if (
            role
            and role.value in {"applicant", "co_applicant", "borrower", "co_borrower"}
            and signs
            and signs.value is True
        ):
            return {
                "application_party_id": link["id"],
                "role_fact_id": role.fact_id,
                "signs_note_fact_id": signs.fact_id,
            }
    return None


def _record_group(
    rt: Runtime,
    application_id: str,
    *,
    borrower_party_id: str,
    closing_date: date,
    closing_evidence: str,
    members: Sequence[Mapping[str, Any]],
    costs: Sequence[Mapping[str, Any]],
    by: str,
    replaces_group_id: str | None = None,
    status: str = "planned",
    actual_document_id: str | None = None,
) -> str:
    """Record one planned group and its cost shares; replacement is a new immutable revision."""
    _text(by, "Recording actor")
    if status != "planned" or actual_document_id is not None:
        raise FactError("Actual co-closing cannot be certified from the available document links.")
    if not isinstance(closing_date, date):
        raise FactError("A planned closing date is required.")
    evidence = _text(closing_evidence, "Closing evidence")
    if not isinstance(members, (list, tuple)) or len(members) < 2 or not isinstance(costs, (list, tuple)) or not costs:
        raise FactError("Provide at least two group members and one shared cost.")
    if not rt.conn.execute("SELECT 1 FROM application WHERE id = ?", (application_id,)).fetchone():
        raise FactError("The application does not exist.")
    borrower_versions = _borrower_versions(rt, application_id, borrower_party_id)
    if borrower_versions is None:
        raise FactError("Select an applicant who signs the note for this application.")
    if d22_policy(rt, rt.clock.today()) == "review":
        raise FactError("The dated D22 allocation decision needs review.")
    policy = _allocation_policy(rt)
    if policy is None or policy[0] != "pro_rata_by_principal":
        raise FactError("The current EIR allocation policy is unavailable or unsupported.")
    normalized = []
    seen = set()
    for member in members:
        if not isinstance(member, Mapping):
            raise FactError("Each member must be an object.")
        request_id = _text(member.get("credit_request_id"), "Credit request")
        if (
            request_id in seen
            or not rt.conn.execute(
                "SELECT 1 FROM credit_request WHERE id = ? AND application_id = ?", (request_id, application_id)
            ).fetchone()
        ):
            raise FactError("Group members must be distinct credit requests of this application.")
        seen.add(request_id)
        requirement = member.get("stock_requirement")
        if requirement not in ("required", "not_required", "unknown"):
            raise FactError("Select a stock requirement for each request.")
        stock_evidence = _text(member.get("stock_evidence"), "Stock requirement evidence")
        fact_id, principal = _principal(rt, request_id)
        normalized.append(
            {
                "credit_request_id": request_id,
                "stock_requirement": requirement,
                "stock_evidence": stock_evidence,
                "principal_fact_id": fact_id,
                "principal": str(principal),
            }
        )
    normalized.sort(key=lambda row: row["credit_request_id"])
    active = _active(rt, application_id)
    prior = next((row for row in active if row["group_id"] == replaces_group_id), None)
    if replaces_group_id and prior is None:
        raise FactError("Select the current group revision for replacement.")
    if prior is not None:
        prior_members = {m["credit_request_id"] for m in json.loads(prior["snapshot"])["members"]}
        if seen != prior_members or borrower_party_id != prior["borrower_party_id"]:
            raise FactError("A replacement must retain the same borrower and credit requests.")
    for row in active:
        if prior is not None and row["group_id"] == prior["group_id"]:
            continue
        if seen & {m["credit_request_id"] for m in json.loads(row["snapshot"])["members"]}:
            raise FactError("A credit request already belongs to another current group.")
    saved_costs = []
    used_sources: set[str] = set()
    for cost in costs:
        if not isinstance(cost, Mapping):
            raise FactError("Each shared cost must be an object.")
        kind = cost.get("kind")
        if kind not in ("stock", "origination"):
            raise FactError("Only required stock and eligible origination charges may be shared.")
        amount = _amount(cost.get("amount"))
        source = _text(cost.get("source_reference"), "Cost evidence")
        description = _text(cost.get("description"), "Cost description")
        if (
            source in used_sources
            or rt.conn.execute("SELECT 1 FROM fee WHERE id = ?", (source,)).fetchone()
            or rt.conn.execute("SELECT 1 FROM stock_purchase WHERE id = ?", (source,)).fetchone()
        ):
            raise FactError("A shared cost needs its own distinct source.")
        used_sources.add(source)
        if kind == "stock":
            if any(m["stock_requirement"] == "unknown" for m in normalized):
                raise FactError("Resolve each member's stock requirement before allocating stock.")
            eligible = [m for m in normalized if m["stock_requirement"] == "required"]
        else:
            if (
                cost.get("paid_by") != "applicant"
                or cost.get("paid_to_category") != "creditor"
                or cost.get("one_time_loan_making_charge") is not True
            ):
                raise FactError(
                    "A shared origination charge must be paid by the borrower to the lender for making the loan."
                )
            eligible = normalized
        if not eligible:
            raise FactError("No group member is eligible for this cost.")
        shares = allocate(amount, [Decimal(m["principal"]) for m in eligible])
        expected = {m["credit_request_id"]: str(share) for m, share in zip(eligible, shares, strict=True)}
        supplied = cost.get("shares")
        if supplied is not None and (
            not isinstance(supplied, Mapping)
            or set(supplied) != set(expected)
            or any(_amount(supplied[key]) != Decimal(value) for key, value in expected.items())
        ):
            raise FactError("Shares must follow policy and reconcile exactly to the shared cost.")
        saved_costs.append(
            {
                "cost_id": new_id(),
                "kind": kind,
                "amount": str(amount),
                "description": description,
                "source_reference": source,
                "shares": expected,
                "eligibility": (
                    {"paid_by": "applicant", "paid_to_category": "creditor", "one_time_loan_making_charge": True}
                    if kind == "origination"
                    else None
                ),
            }
        )
    for row in rt.conn.execute(
        "SELECT g.* FROM eir_closing_group g WHERE NOT EXISTS "
        "(SELECT 1 FROM eir_closing_group newer WHERE newer.replaces_group_id = g.group_id)"
    ):
        if prior is not None and row["group_id"] == prior["group_id"]:
            continue
        if used_sources & {c["source_reference"] for c in json.loads(row["snapshot"])["costs"]}:
            raise FactError("That cost source is already shared by another current group.")
    group_id = new_id()
    snapshot = {
        "members": normalized,
        "costs": saved_costs,
        "policy_method": policy[0],
        "borrower_versions": borrower_versions,
    }
    with transaction(rt.conn):
        rt.conn.execute(
            "INSERT INTO eir_closing_group (group_id, application_id, borrower_party_id, closing_date, "
            "closing_evidence, policy_version_id, replaces_group_id, snapshot, recorded_at, recorded_by) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                group_id,
                application_id,
                borrower_party_id,
                closing_date.isoformat(),
                evidence,
                policy[1],
                replaces_group_id,
                json.dumps(snapshot, sort_keys=True),
                rt.clock.now().isoformat(),
                by,
            ),
        )
    return group_id


def record_group(
    rt: Runtime,
    application_id: str,
    *,
    borrower_party_id: str,
    closing_date: date,
    closing_evidence: str,
    members: Sequence[Mapping[str, Any]],
    costs: Sequence[Mapping[str, Any]],
    by: str,
    replaces_group_id: str | None = None,
    status: str = "planned",
    actual_document_id: str | None = None,
) -> str:
    """Atomically validate and record one immutable planned group revision."""
    with transaction(rt.conn):
        # Obtain SQLite's write reservation before reading active membership or source identities.
        rt.conn.execute("UPDATE eir_closing_group SET group_id = group_id WHERE 0")
        return _record_group(
            rt,
            application_id,
            borrower_party_id=borrower_party_id,
            closing_date=closing_date,
            closing_evidence=closing_evidence,
            members=members,
            costs=costs,
            by=by,
            replaces_group_id=replaces_group_id,
            status=status,
            actual_document_id=actual_document_id,
        )


def group_cost_shares(rt: Runtime, credit_request_id: str) -> GroupShares:
    """Resolve active shares only when every captured principal and policy version remains current."""
    request = rt.conn.execute("SELECT application_id FROM credit_request WHERE id = ?", (credit_request_id,)).fetchone()
    if request is None:
        return GroupShares("review", reason="Credit request does not exist.")
    for row in _active(rt, request["application_id"]):
        snapshot = json.loads(row["snapshot"])
        if credit_request_id not in {m["credit_request_id"] for m in snapshot["members"]}:
            continue
        group_id = row["group_id"]
        if _borrower_versions(rt, request["application_id"], row["borrower_party_id"]) is None:
            return GroupShares(
                "review", reason="The recorded borrower no longer signs for this application.", group_id=group_id
            )
        policy = _allocation_policy(rt)
        if policy is None or policy[0] != snapshot["policy_method"] or policy[1] != row["policy_version_id"]:
            return GroupShares("review", reason="Allocation policy changed; recertify the group.", group_id=group_id)
        try:
            for member in snapshot["members"]:
                fact_id, amount = _principal(rt, member["credit_request_id"])
                if fact_id != member["principal_fact_id"] or amount != Decimal(member["principal"]):
                    return GroupShares(
                        "review", reason="A group principal changed; recertify the group.", group_id=group_id
                    )
        except FactError:
            return GroupShares("review", reason="A group principal is missing; recertify the group.", group_id=group_id)
        try:
            recorded_day = date.fromisoformat(row["recorded_at"][:10])
            decision = d22_policy(rt, recorded_day)
            if decision == "review":
                return GroupShares("review", reason="D22: The dated cost decision needs review.", group_id=group_id)
            if decision == "active":
                members = {member["credit_request_id"] for member in snapshot["members"]}
                for cost in snapshot["costs"]:
                    amount = _amount(cost["amount"])
                    allocations = cost["shares"]
                    if not isinstance(allocations, dict) or not set(allocations) <= members:
                        raise ValueError
                    if sum((_amount(value) for value in allocations.values()), Decimal(0)) != amount:
                        raise ValueError
        except (KeyError, TypeError, ValueError, FactError):
            return GroupShares("review", reason="D22: Shared costs do not reconcile to exact cents.", group_id=group_id)
        shares = tuple(
            CostShare(
                group_id,
                c["cost_id"],
                c["kind"],
                Decimal(c["shares"][credit_request_id]),
                row["policy_version_id"],
                c["source_reference"],
            )
            for c in snapshot["costs"]
            if credit_request_id in c["shares"]
        )
        return GroupShares("resolved", shares, group_id=group_id)
    return GroupShares("not_grouped")


def group_details(rt: Runtime, application_id: str, group_id: str) -> dict[str, Any] | None:
    """Read exactly one immutable group revision and its replacement link."""
    row = rt.conn.execute(
        "SELECT * FROM eir_closing_group WHERE application_id = ? AND group_id = ?", (application_id, group_id)
    ).fetchone()
    if row is None:
        return None
    snapshot = json.loads(row["snapshot"])
    replacement = rt.conn.execute(
        "SELECT group_id FROM eir_closing_group WHERE replaces_group_id = ?", (group_id,)
    ).fetchone()
    costs = []
    for cost in snapshot["costs"]:
        costs.append(
            {
                **cost,
                "shares": [
                    {"credit_request_id": request_id, "amount": amount} for request_id, amount in cost["shares"].items()
                ],
            }
        )
    return {
        "group_id": group_id,
        "application_id": application_id,
        "borrower_party_id": row["borrower_party_id"],
        "closing_date": row["closing_date"],
        "closing_evidence": row["closing_evidence"],
        "status": "planned",
        "policy_method": snapshot["policy_method"],
        "policy_version_id": row["policy_version_id"],
        "members": snapshot["members"],
        "borrower_versions": snapshot["borrower_versions"],
        "costs": costs,
        "replaces_group_id": row["replaces_group_id"],
        "replaced_by_group_id": replacement[0] if replacement else None,
        "recorded_at": row["recorded_at"],
        "recorded_by": row["recorded_by"],
    }

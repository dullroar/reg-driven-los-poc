"""Policy-scoped flood escrow evidence for AR-16 at origination."""

import json
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

from los.rules.base import INDETERMINATE, MissingFact, RuleContext

UNKNOWN = "Unknown"
REVOCABLE = frozenset(
    {
        "business_agricultural",
        "subordinate_senior_coverage",
        "association_policy",
        "home_equity_line",
        "nonperforming",
        "short_term",
    }
)


@dataclass(frozen=True)
class Assessment:
    required: bool | str
    notice: bool | str
    conditional: bool
    policies: list[dict[str, Any]]
    missing: tuple[str, ...] = ()


def _lender_exception(ctx: RuleContext, transaction: date) -> bool | str:
    try:
        threshold = Decimal("1000000000")
        if ctx.binding_status() != "legacy":
            profile_row = ctx.setting(
                "policy.native.flood_escrow_lender_profile",
                unit="none",
                selector="effective_date",
                value_type="text",
                as_of=transaction,
            )
            cutoff_row = ctx.setting(
                "fzd.flood_escrow.small_institution_assets",
                unit="USD",
                selector="event_date",
                value_type="decimal",
                as_of=transaction,
            )
            if (
                profile_row is None
                or cutoff_row is None
                or ctx.binding_status() != "matched"
                or profile_row.bundle_id != ctx.matched_release()
                or cutoff_row.bundle_id != ctx.matched_release()
            ):
                return UNKNOWN
            threshold = cutoff_row.value
            if not isinstance(threshold, Decimal) or not threshold.is_finite() or threshold <= 0:
                return UNKNOWN
            profile = json.loads(profile_row.value)
        else:
            profile = json.loads(ctx.param("flood_escrow_lender_profile"))
        if not isinstance(profile, dict) or type(profile.get("claim")) is not bool:
            return UNKNOWN
        if not profile["claim"]:
            return False
        old_law = profile["prior_law_required_escrow"]
        old_policy = profile["prior_consistent_escrow_policy"]
        if type(old_law) is not bool or type(old_policy) is not bool:
            return UNKNOWN
        if old_law or old_policy:
            return False
        assets = profile["assets_by_year"]
        amounts = []
        for year in (transaction.year - 2, transaction.year - 1):
            try:
                amount = Decimal(str(assets[str(year)]))
                amounts.append(amount if amount.is_finite() and amount >= 0 else None)
            except (KeyError, TypeError, ValueError, InvalidOperation):
                amounts.append(None)
        if any(amount is not None and amount < threshold for amount in amounts):
            return True
        if any(amount is None for amount in amounts):
            return UNKNOWN
        if transaction < date(transaction.year, 7, 1):
            prior = Decimal(str(assets[str(transaction.year - 3)]))
            if not prior.is_finite() or prior < 0:
                return UNKNOWN
            return prior < threshold
        return False
    except (KeyError, TypeError, ValueError, InvalidOperation, MissingFact):
        return UNKNOWN


def _payment_exception(value: Any) -> bool | str:
    if value is None:
        return False
    if not isinstance(value, dict):
        return UNKNOWN
    days = value.get("days_past_due")
    previous = value.get("prior_nonperforming")
    modified = value.get("permanently_modified")
    cured = value.get("fully_cured")
    if type(days) is not int or days < 0 or any(type(item) is not bool for item in (previous, modified, cured)):
        return UNKNOWN
    return not (modified or cured) and (days >= 90 or previous)


def _join(values: list[bool | str]) -> bool | str:
    if any(value is True for value in values):
        return True
    return UNKNOWN if any(value == UNKNOWN for value in values) else False


def _association_policy(ctx: RuleContext, policy: str, claimed: bool) -> bool | str:
    provider = ctx.fact("insurance_policy", policy, "flood_escrow_association_provider", default=None)
    expense = ctx.fact("insurance_policy", policy, "flood_escrow_common_expense", default=None)
    if "N" in (provider, expense) or (provider is None and expense is None and not claimed):
        return False
    if provider != "Y" or expense != "Y":
        return UNKNOWN
    kind = ctx.fact("insurance_policy", policy, "policy_kind", default=None)
    if kind == "nfip":
        return True
    if kind == "private":
        basis = ctx.fact("insurance_policy", policy, "private_policy_basis", default=None)
        if basis in {"compliance_aid_statement", "mandatory_acceptance_reviewed", "discretionary_acceptance"}:
            return True
    return UNKNOWN


def assess_escrow(
    ctx: RuleContext,
    request_id: str,
    link_id: str,
    collateral_id: str,
    local_buildings: list[dict[str, Any]],
    all_buildings: list[dict[str, Any]],
    required_total: Decimal,
) -> Assessment:
    """Return local per-policy facts without treating unknown or optional coverage as required."""
    if required_total == 0:
        return Assessment(UNKNOWN, UNKNOWN, False, [], ("flood_escrow:zero_balance_review",))
    purpose = ctx.outcome("AR-01", request_id).outcome
    dwelling = ctx.outcome("AR-02", collateral_id)
    residential = dwelling.details.get("residential_improved_real_estate_flood")
    collateral_type = ctx.fact("collateral", collateral_id, "collateral_type")
    if collateral_type == "manufactured_home":
        residential = True
    if dwelling.outcome == INDETERMINATE and collateral_type != "manufactured_home":
        residential = None
    transaction = ctx.fact("credit_request", request_id, "flood_escrow_transaction_date", default=None)
    if transaction is None:
        transaction = ctx.as_of
    if type(transaction) is not date:
        transaction = None
    if ctx.binding_status() != "legacy":
        applicability = (
            ctx.setting(
                "fzd.flood_escrow.applicability",
                unit="none",
                selector="event_date",
                value_type="object",
                as_of=transaction,
            )
            if transaction is not None
            else None
        )
        expected = {
            "activities": "made, increased, extended or renewed",
            "activity_on_or_after": "2016-01-01",
            "collateral": "residential improved real estate or mobile home",
            "exceptions": "paragraphs (a)(2) and (c)",
        }
        if (
            applicability is None
            or ctx.binding_status() != "matched"
            or applicability.bundle_id != ctx.matched_release()
            or applicability.value != expected
        ):
            return Assessment(
                UNKNOWN, UNKNOWN, False, [], ("setting:fzd.flood_escrow.applicability:verified_dated_row",)
            )
    if transaction is not None and transaction < date(2016, 1, 1):
        return Assessment(UNKNOWN, UNKNOWN, False, [], ("flood_escrow:historic_transaction",))
    lender = _lender_exception(ctx, transaction) if transaction else UNKNOWN
    payment = _payment_exception(ctx.fact("credit_request", request_id, "flood_escrow_payment_status", default=None))
    heloc = ctx.fact("credit_request", request_id, "home_equity_line", default=False)
    term = ctx.fact("credit_request", request_id, "term_months", default=None)
    lien = ctx.fact("collateral_link", link_id, "lien_position", default=None)
    senior = ctx.fact("collateral_link", link_id, "senior_lien_flood_coverage_adequate", default=None)
    common: list[str] = []
    uncertain = False
    if purpose in ("business_commercial", "agricultural"):
        common.append("business_agricultural")
    elif purpose != "consumer":
        uncertain = True
    if heloc is True:
        common.append("home_equity_line")
    elif heloc not in (False, None):
        uncertain = True
    if type(term) is int and term <= 12:
        common.append("short_term")
    elif type(term) is not int:
        uncertain = True
    if payment is True:
        common.append("nonperforming")
    elif payment == UNKNOWN:
        uncertain = True
    if lender is True:
        common.append("small_lender")
    elif lender == UNKNOWN:
        uncertain = True
    if type(lien) is int and lien > 1:
        if senior == "Y":
            common.append("subordinate_senior_coverage")
        elif senior != "N":
            uncertain = True
    elif type(lien) is not int:
        uncertain = True
    if residential is not True and residential is not False:
        uncertain = True

    local_required = [building for building in local_buildings if building["status"] == "designated_loan"]
    all_required = [building for building in all_buildings if building["status"] == "designated_loan"]
    flags = []
    building_links = {link for building in all_buildings for link in building.get("link_ids", [building["link_id"]])}
    building_collaterals = {ctx.parent("collateral_link", link, "collateral") for link in building_links}
    for other_id in sorted(building_collaterals):
        other = ctx.outcome("AR-02", other_id)
        flag = other.details.get("residential_improved_real_estate_flood")
        if ctx.fact("collateral", other_id, "collateral_type") == "manufactured_home":
            flag = True
        flags.append(flag if other.outcome != INDETERMINATE or flag is True else None)
    mixed_unknown = len(set(flags)) > 1 or any(flag is None for flag in flags)
    if mixed_unknown and residential is False:
        residential = None
        uncertain = True
    links = ctx.children("credit_request", request_id, "collateral_link") or [link_id]
    collaterals = {ctx.parent("collateral_link", link, "collateral") for link in links}
    policies = [
        (policy, owner)
        for owner in sorted(collaterals)
        for policy in ctx.children("collateral", owner, "insurance_policy")
    ]
    identities: dict[tuple[str, str], list[str]] = {}
    for policy, _owner in policies:
        kind = ctx.fact("insurance_policy", policy, "coverage_type", default=None)
        start = ctx.fact("insurance_policy", policy, "effective_date", default=None)
        end = ctx.fact("insurance_policy", policy, "expiry_date", default=None)
        if (
            kind not in (None, "flood")
            or not isinstance(start, date)
            or not isinstance(end, date)
            or transaction is None
            or not start <= transaction <= end
        ):
            continue
        carrier = ctx.fact("insurance_policy", policy, "carrier", default=None)
        number = ctx.fact("insurance_policy", policy, "policy_number", default=None)
        if isinstance(carrier, str) and carrier.strip() and isinstance(number, str) and number.strip():
            key = (carrier.strip().casefold(), number.strip().casefold())
            identities.setdefault(key, []).append(policy)
    duplicates = {policy for members in identities.values() if len(set(members)) > 1 for policy in members}
    if duplicates:
        # A repeated policy number is not another layer of insurance. Without
        # version lineage, do not choose which schedule represents the policy.
        uncertain = True
        policies = [(policy, owner) for policy, owner in policies if policy not in duplicates]
    group_coverage = {building["building_id"]: Decimal(0) for building in all_required}
    for policy, owner in policies:
        if _association_policy(ctx, policy, False) is not True:
            continue
        if ctx.fact("insurance_policy", policy, "coverage_type", default=None) not in (None, "flood"):
            continue
        start = ctx.fact("insurance_policy", policy, "effective_date", default=None)
        end = ctx.fact("insurance_policy", policy, "expiry_date", default=None)
        if (
            not isinstance(start, date)
            or not isinstance(end, date)
            or transaction is None
            or not start <= transaction <= end
        ):
            continue
        coverage = ctx.fact("insurance_policy", policy, "building_coverage", default=None)
        allocations = ctx.fact("insurance_policy", policy, "building_allocations", default=None)
        owned = [item for item in all_required if item["collateral_id"] == owner]
        if allocations is None and len(owned) == 1:
            allocations = {owned[0]["building_id"]: coverage}
        if not isinstance(allocations, dict) or not isinstance(coverage, Decimal):
            continue
        try:
            schedule = {key: Decimal(str(value)) for key, value in allocations.items()}
            if (
                any(not value.is_finite() or value < 0 for value in schedule.values())
                or sum(schedule.values(), Decimal(0)) > coverage
            ):
                continue
        except (InvalidOperation, TypeError, ValueError):
            continue
        for building_id in group_coverage:
            group_coverage[building_id] += schedule.get(building_id, Decimal(0))
    group_complete = all(group_coverage[item["building_id"]] > 0 for item in all_required) and (
        sum(min(group_coverage[item["building_id"]], Decimal(item["cap"])) for item in all_required) >= required_total
    )
    association_claim = ctx.fact("collateral", collateral_id, "association_paid_flood_policy", default=False)
    if association_claim not in (False, None) and not policies:
        uncertain = True
    entries = []
    for building in local_required:
        matches: list[tuple[str, Decimal, bool | str]] = []
        for policy, owner in policies:
            kind = ctx.fact("insurance_policy", policy, "coverage_type", default=None)
            if kind == UNKNOWN:
                uncertain = True
                continue
            if kind not in (None, "flood"):
                continue
            start = ctx.fact("insurance_policy", policy, "effective_date", default=None)
            end = ctx.fact("insurance_policy", policy, "expiry_date", default=None)
            if not isinstance(start, date) or not isinstance(end, date) or transaction is None:
                uncertain = True
                continue
            if not start <= transaction <= end:
                continue
            allocations = ctx.fact("insurance_policy", policy, "building_allocations", default=None)
            coverage = ctx.fact("insurance_policy", policy, "building_coverage", default=None)
            owned_buildings = [item for item in all_required if item["collateral_id"] == owner]
            if allocations is None and len(owned_buildings) == 1:
                if owned_buildings[0]["building_id"] != building["building_id"]:
                    continue
                amount = coverage
            elif isinstance(allocations, dict):
                try:
                    scheduled = [Decimal(str(value)) for value in allocations.values()]
                    if (
                        not isinstance(coverage, Decimal)
                        or any(not value.is_finite() or value < 0 for value in scheduled)
                        or sum(scheduled, Decimal(0)) > coverage
                    ):
                        uncertain = True
                        continue
                except (InvalidOperation, TypeError, ValueError):
                    uncertain = True
                    continue
                amount = allocations.get(building["building_id"])
                if amount is None:
                    continue
            else:
                if owner != collateral_id and all(
                    item["building_id"] != building["building_id"] for item in owned_buildings
                ):
                    continue
                uncertain = True
                continue
            try:
                amount = Decimal(str(amount))
                if not amount.is_finite() or amount <= 0 or not isinstance(coverage, Decimal) or amount > coverage:
                    uncertain = True
                    continue
            except (InvalidOperation, TypeError, ValueError):
                uncertain = True
                continue
            group = _association_policy(ctx, policy, association_claim not in (False, None))
            matches.append((policy, min(amount, Decimal(building["cap"])), group))
        contents = ctx.fact("credit_request", request_id, "flood_contents_collateral", default=None)
        group_contents_unknown = (
            isinstance(contents, dict) and contents.get("pledged") is True and any(item[2] is True for item in matches)
        )
        if group_contents_unknown:
            # The group policy may include contents, but this projection only allocates building amounts.
            matches.append((None, Decimal(0), UNKNOWN))
        elif not matches:
            matches = [(None, Decimal(0), False)]
        elif len(all_required) == 1 and sum(item[1] for item in matches) < required_total:
            matches.append((None, Decimal(0), False))
        elif len(all_required) > 1 and not group_complete and all(item[2] is True for item in matches):
            matches.append((None, Decimal(0), UNKNOWN))
        for policy_id, amount, group in matches:
            bases = [*common]
            if group is True:
                bases.append("association_policy")
            policy_unknown = uncertain or group == UNKNOWN
            if residential is False:
                required: bool | str = False
            elif bases:
                required = False
            elif policy_unknown:
                required = UNKNOWN
            else:
                required = True
            # Unplaced coverage is a pending borrower policy, not a record of an existing policy.
            if len(matches) > 1 and policy_id is not None:
                total = sum(item[1] for item in matches)
                group_total = sum(item[1] for item in matches if item[2] is True)
                other = total - amount
                if len(all_required) > 1 and len({item[2] for item in matches if item[0] is not None}) > 1:
                    required = UNKNOWN
                if group_complete and not group_contents_unknown and group is not True:
                    continue  # the qualifying group policies supply the complete required layer
                if total > required_total and group_total < required_total and other >= required_total:
                    required = UNKNOWN  # the record does not identify which excess layer is required
            stable = {"small_lender"}
            if residential is False or any(basis in stable for basis in bases):
                notice: bool | str = False
            else:
                notice = True if required is True or any(basis in REVOCABLE for basis in bases) else required
            entries.append(
                {
                    "credit_request_id": request_id,
                    "structure_id": building["structure_id"],
                    "determination_id": building["determination_id"],
                    "building_id": building["building_id"],
                    "policy_id": policy_id,
                    "escrow_required": required,
                    "exception_bases": bases,
                    "escrow_notice_required": notice,
                }
            )
    required = _join([item["escrow_required"] for item in entries])
    notice = _join([item["escrow_notice_required"] for item in entries])
    conditional = notice is True and any(
        any(basis in REVOCABLE for basis in item["exception_bases"]) for item in entries
    )
    loan_exception = {"business_agricultural", "home_equity_line", "short_term", "nonperforming", "small_lender"}
    missing = (
        ("flood_escrow:policy_scope_or_exception",)
        if any(item["escrow_required"] == UNKNOWN for item in entries)
        or (mixed_unknown and not any(basis in loan_exception for basis in common))
        else ()
    )
    return Assessment(required, notice, conditional, entries, missing)

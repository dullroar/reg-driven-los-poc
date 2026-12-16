"""AR-15 Lending limit and attribution (specification Part II, section 5; 12 CFR 614.4350 to 614.4359).

| Condition                                                                     | Outcome       |
| The total of each borrower, with the new commitment, is at or below the limit | within_limit  |
| The total of a borrower, with the new commitment, is over the limit           | over_limit    |
| A needed fact is absent or Unknown                                            | indeterminate |

The limit is `lending_limit_pct` of `lending_limit_base` (12 CFR 614.4353). The total of a borrower A is the
existing exposure of A, related parties under a supported full attribution basis, documented scoped guarantee
liability, and the new commitment. A related party B is attributed to A when a relationship from A to B is:

- documented guarantee liability for a specific obligation (12 CFR 614.4359(a)(1));
- `owns` with `ownership_pct` at or above `attribution_control_ownership_pct` (control);
- `owns` or `controls_votes` with `voting_pct` at or above `attribution_control_voting_pct`, and a control
  condition is met (control);
- `supplies_receipts_to` with `receipts_share_pct` at or above `attribution_interdependence_pct`
  (financial interdependence);
- `commingled_with`, in either direction (financial interdependence).

A stricter internal hold limit (`internal_hold_limit_pct`) sets a warning flag. It does not change the outcome.

Subject: an application. Reads: `role` of each `application_party` row; `existing_exposure` of each borrower
party and of each related party; the facts of the `party_relationship` rows of each borrower; the loan amount
of each credit request of the application; the parameters `lending_limit_base`, `lending_limit_pct`,
`internal_hold_limit_pct` and the three attribution parameters.
"""

from datetime import date
from decimal import ROUND_DOWN, Decimal, InvalidOperation
from typing import Any

from los.rules.base import INDETERMINATE, MissingFact, Result, RuleContext, rule
from los.rules.relationships import is_effective
from los.spec import implements

WITHIN_LIMIT = "within_limit"
OVER_LIMIT = "over_limit"
OUTCOMES = (WITHIN_LIMIT, OVER_LIMIT, INDETERMINATE)

BORROWER_ROLES = {"applicant", "co_applicant", "borrower", "co_borrower"}
CITES = ("12 CFR 614.4350", "12 CFR 614.4353", "12 CFR 614.4358", "12 CFR 614.4359")
ZERO = Decimal("0.00")
CENT = Decimal("0.01")


class IncludedExposureConflict(Exception):
    """Distinct guarantees claimed as included exceed the provider's recorded total."""

    def __init__(self, party_id: str, included: Decimal, exposure: Decimal):
        self.party_id = party_id
        self.included = included
        self.exposure = exposure


class ReceiptsEvidenceMissing(Exception):
    """The receipts percentage does not establish both legal conditions."""

    def __init__(self, relationship_id: str):
        self.references = (
            f"party_relationship:{relationship_id}:receipts_supply_obligation_evidence",
            f"party_relationship:{relationship_id}:debt_service_dependency_evidence",
        )


@rule("AR-15", subject="application", depends_on=(), version="2", outcomes=OUTCOMES)
@implements("AR-15", "044", "045")
def lending_limit(ctx: RuleContext, application_id: str) -> Result:
    borrower_ids = _borrower_party_ids(ctx, application_id)
    if not borrower_ids:
        return Result(
            INDETERMINATE,
            rationale="The application has no borrower, so the rule cannot compute a borrower total.",
            cites=CITES,
            missing_facts=(f"application:{application_id}:borrower",),
        )

    # "Makes a loan" includes a new commitment (12 CFR 614.4350(c)). All borrowers are liable for it.
    new_commitment = ZERO
    for credit_request_id in ctx.children("application", application_id, "credit_request"):
        new_commitment += _loan_amount(ctx, credit_request_id)

    binding = ctx.binding_status()
    if binding == "review":
        raise MissingFact("setting", "binding", "matched_release")
    local_override = None
    if binding == "legacy":
        base = ctx.param("lending_limit_base")
        limit = _share_of(base, ctx.param("lending_limit_pct"))
    else:
        base_row = ctx.setting(
            "policy.native.lending_limit_base", unit="USD", selector="event_date", value_type="decimal"
        )
        limit_row = ctx.setting(
            "llim.borrower.maximum_fraction", unit="percent", selector="event_date", value_type="decimal"
        )
        if base_row is None or limit_row is None:
            return Result(
                INDETERMINATE,
                details={
                    "settings": [_setting_evidence(r) for r in ctx.setting_reads],
                    "legal_threshold": "unavailable",
                    "internal_warning": "unavailable",
                    "candidate_base": str(base_row.value) if base_row is not None else None,
                    "dated_legal_fraction": str(limit_row.value) if limit_row is not None else None,
                },
                rationale=(
                    "A dated base and legal limit are both required; the synthetic base is not "
                    "a portfolio reconciliation."
                ),
                missing_facts=tuple(
                    f"setting:{key}:verified_dated_row"
                    for key, row in (
                        ("policy.native.lending_limit_base", base_row),
                        ("llim.borrower.maximum_fraction", limit_row),
                    )
                    if row is None
                ),
            )
        exposure_row = ctx.setting("llim.exposure_and_base", unit="none", selector="event_date", value_type="object")
        attribution_row = ctx.setting(
            "llim.related_borrower.attribution", unit="none", selector="event_date", value_type="object"
        )
        if not _dated_authorities_agree(ctx, limit_row, exposure_row, attribution_row):
            return Result(
                INDETERMINATE,
                details={
                    "settings": [_setting_evidence(r) for r in ctx.setting_reads],
                    "portfolio_reconciliation": "review_required",
                },
                rationale="Dated lending-limit and attribution authorities must agree with the native calculation.",
                missing_facts=("setting:llim.authorities:verified_agreement",),
            )
        base = base_row.value
        limit = _share_of(base, limit_row.value)
        native_base = ctx.param("lending_limit_base")
        if Decimal(native_base) != base:
            selected = ctx.approved_local_parameter("lending_limit_base", base_row)
            if (
                selected is not None
                and selected.status == "local_unpublished"
                and selected.value == native_base
                and str(selected.version) == ctx.params_read["lending_limit_base"]
                and isinstance(selected.value, Decimal)
                and selected.value.is_finite()
                and selected.value > 0
            ):
                base = selected.value
                limit = _share_of(base, limit_row.value)
                local_override = {
                    "status": "local_unpublished",
                    "comparison": "divergent",
                    "release_base": str(base_row.value),
                    "local_base": str(base),
                    "parameter_version": selected.version,
                    "change_id": selected.change_id,
                }
            else:
                return Result(
                    INDETERMINATE,
                    details={
                        "settings": [_setting_evidence(r) for r in ctx.setting_reads],
                        "candidate_base": str(base),
                        "native_base": str(native_base),
                        "legal_threshold": "unavailable",
                        "internal_warning": "unavailable",
                        "portfolio_reconciliation": "review_required",
                    },
                    rationale="The approved native base must match the dated release base.",
                    missing_facts=(f"application:{application_id}:portfolio_reconciliation",),
                )

    review_details = (
        {
            "settings": [_setting_evidence(r) for r in ctx.setting_reads],
            **({"local_parameter_override": local_override} if local_override is not None else {}),
            "portfolio_reconciliation": "review_required",
            "portfolio_reconciliation_missing": f"application:{application_id}:portfolio_reconciliation",
            "d16_review": _d16_review(ctx, application_id),
        }
        if binding == "matched"
        else {}
    )

    # A recorded own exposure above the limit proves excess without estimating missing attribution.
    recorded = {party: ctx.fact("party", party, "existing_exposure", default=None) for party in borrower_ids}
    known_over = {party: value for party, value in recorded.items() if isinstance(value, Decimal) and value > limit}
    strongest = max(known_over, key=lambda party: known_over[party]) if known_over else None
    totals: dict[str, Decimal] = {}
    attributed_ids: set[str] = set()

    def lower_bound(reason: str, *, missing: tuple[str, ...] = (), extra: dict[str, str] | None = None) -> Result:
        assert strongest is not None
        bound = known_over[strongest]
        hold_limit = _share_of(base, ctx.param("internal_hold_limit_pct"))
        return Result(
            OVER_LIMIT,
            details={
                **review_details,
                **(extra or {}),
                "borrower_total": str(bound),
                "total_is_lower_bound": True,
                "limit": str(limit),
                "available": str(limit - bound),
                "by_party": {strongest: str(bound)},
                "attributed_party_ids": sorted(attributed_ids),
                "new_commitment": str(new_commitment),
                "over_internal_hold_limit": bound > hold_limit,
            },
            rationale=(
                f"Borrower {strongest} has recorded exposure {bound}, a lower bound above "
                f"the limit of {limit}. {reason}"
            ),
            cites=CITES,
            missing_facts=missing,
        )

    for party_id in borrower_ids:
        try:
            total = ctx.fact("party", party_id, "existing_exposure")
            _review_guarantee_interdependence(ctx, party_id)
            related_ids = _attributed_party_ids(ctx, party_id)
            attributed_ids |= related_ids
            for related_id in sorted(related_ids):
                total += ctx.fact("party", related_id, "existing_exposure")
            guarantee_total, guarantee_parties = _guarantee_liability(ctx, party_id, related_ids)
        except ReceiptsEvidenceMissing as missing:
            if strongest is not None:
                return lower_bound("Receipts attribution evidence needs review.", missing=missing.references)
            return Result(
                INDETERMINATE,
                details={**review_details, "receipts_attribution": "review_required"},
                rationale="The receipts share alone does not establish the separate attribution conditions.",
                cites=CITES,
                missing_facts=missing.references,
            )
        except MissingFact as missing:
            if strongest is not None:
                return lower_bound("The remaining exposure needs review.", missing=(missing.reference,))
            raise
        except IncludedExposureConflict as conflict:
            conflict_details = {
                "party_id": conflict.party_id,
                "included_guarantees": str(conflict.included),
                "recorded_exposure": str(conflict.exposure),
                "limit": str(limit),
            }
            text = (
                f"Borrower {conflict.party_id} has recorded exposure {conflict.exposure}, but "
                f"distinct guarantees claimed as included total {conflict.included}. Review the conflict."
            )
            if strongest is not None:
                return lower_bound(text, extra=conflict_details)
            return Result(INDETERMINATE, details=conflict_details, rationale=text, cites=CITES)
        attributed_ids |= guarantee_parties
        totals[party_id] = total + guarantee_total + new_commitment

    largest_party = max(sorted(totals), key=lambda party: totals[party])
    borrower_total = totals[largest_party]
    available = limit - borrower_total
    # The internal hold limit is a warning for the decision gate. It never changes the legal outcome.
    hold_limit = _share_of(base, ctx.param("internal_hold_limit_pct"))

    details = {
        **review_details,
        "borrower_total": str(borrower_total),
        "limit": str(limit),
        "available": str(available),
        "attributed_party_ids": sorted(attributed_ids),
        "by_party": {party: str(totals[party]) for party in sorted(totals)},
        "over_internal_hold_limit": borrower_total > hold_limit,
        "new_commitment": str(new_commitment),
    }
    if borrower_total > limit:
        return Result(
            OVER_LIMIT,
            details=details,
            rationale=(
                f"With the new commitment of {new_commitment}, borrower {largest_party} has a total of "
                f"{borrower_total}. This is over the lending limit of {limit}."
            ),
            cites=CITES,
        )
    return Result(
        WITHIN_LIMIT,
        details=details,
        rationale=(
            f"With the new commitment of {new_commitment}, the largest borrower total is {borrower_total}. "
            f"This is within the lending limit of {limit}; {available} is available."
        ),
        cites=CITES,
    )


_D16_POLICIES = {
    "exclusion_review": "documented separately approved abundance-of-caution analysis and standards",
    "separate_legal_limit": "15 percent legal limit separate",
    "signed_finance_reconciliation": "signed finance reconciliation with independent total and as-of date",
    "unique_portfolio": "unique obligations and guarantors; document exclusions and prior inclusion",
}


def _d16_review(ctx: RuleContext, application_id: str) -> dict:
    """Hold enterprise evidence independently of the legal and warning calculations."""
    bundle = ctx.matched_release()
    missing = []
    before = 0
    for name, expected in _D16_POLICIES.items():
        key = f"lender.d16.{name}"
        adoption = ctx.policy_adoption(key, unit="none", selector="event_date", value_type="text")
        if adoption.status == "before_adoption" and bundle and adoption.bundle_id == bundle:
            before += 1
            continue
        row = adoption.selected
        if not (
            adoption.status == "active"
            and bundle
            and adoption.bundle_id == bundle
            and row is not None
            and row.bundle_id == bundle
            and row.value == expected
        ):
            missing.append(f"setting:{key}:verified_dated_row")
    if before == len(_D16_POLICIES):
        return {"status": "before_adoption", "missing_facts": []}
    key = "policy.native.lending_limit_base_as_of"
    row = ctx.setting(key, unit="none", selector="effective_date", value_type="text")
    try:
        as_of = date.fromisoformat(row.value) if row is not None and row.bundle_id == bundle else None
    except (TypeError, ValueError):
        as_of = None
    from datetime import timedelta

    prior_month_end = ctx.as_of.replace(day=1) - timedelta(days=1)
    if as_of != prior_month_end:
        missing.append(f"setting:{key}:preceding_month_end")
    missing.extend(
        (
            f"application:{application_id}:signed_finance_reconciliation",
            f"application:{application_id}:unique_portfolio_evidence",
            f"application:{application_id}:exclusion_analysis",
        )
    )
    return {"status": "review_required", "missing_facts": missing}


def _dated_authorities_agree(ctx, limit_row, exposure_row, attribution_row):
    if exposure_row is None or attribution_row is None:
        return False
    exposure, attribution = exposure_row.value, attribution_row.value
    if not isinstance(exposure, dict) or not isinstance(attribution, dict):
        return False
    if (
        exposure.get("operator") != "gt"
        or exposure.get("base") != "monthly lending and leasing limit base at preceding month end"
        or exposure.get("exposure") != "consolidated outstanding loans and undisbursed commitments"
        or attribution.get("operator") != "ge"
        or attribution.get("receipts_condition")
        != "obligation to supply receipts and debt service depends on continuing income"
        or attribution.get("voting_condition") != "one of the stated control conditions"
    ):
        return False
    try:
        pairs = (
            (exposure["percent"], limit_row.value),
            (attribution["stock_percent"], ctx.param("attribution_control_ownership_pct")),
            (attribution["voting_percent"], ctx.param("attribution_control_voting_pct")),
            (attribution["receipts_percent"], ctx.param("attribution_interdependence_pct")),
        )
        for source, native in pairs:
            source_value, native_value = Decimal(source), Decimal(native)
            if not source_value.is_finite() or not native_value.is_finite():
                return False
            if not 0 < source_value <= 100 or source_value / 100 != _fraction(native_value):
                return False
    except (KeyError, TypeError, ValueError, InvalidOperation):
        return False
    return True


def _borrower_party_ids(ctx: RuleContext, application_id: str) -> list[str]:
    """Return each borrower party once, in the order of the application party rows."""
    party_ids: list[str] = []
    for link_id in ctx.children("application", application_id, "application_party"):
        if ctx.fact("application_party", link_id, "role") in BORROWER_ROLES:
            party_id = ctx.parent("application_party", link_id, "party")
            if party_id not in party_ids:
                party_ids.append(party_id)
    return party_ids


def _loan_amount(ctx: RuleContext, credit_request_id: str) -> Decimal:
    """Return the amount of the latest stage that has a fact (architecture section 9)."""
    note_amount = ctx.fact("credit_request", credit_request_id, "note_amount", default=None)
    if note_amount is not None:
        return note_amount
    commitment_amount = ctx.fact("credit_request", credit_request_id, "commitment_amount", default=None)
    if commitment_amount is not None:
        return commitment_amount
    approved_amount = ctx.fact("credit_request", credit_request_id, "approved_amount", default=None)
    if approved_amount is not None:
        return approved_amount
    return ctx.fact("credit_request", credit_request_id, "requested_amount")


def _review_guarantee_interdependence(ctx: RuleContext, party_id: str) -> None:
    """Do not let legacy interdependence alone clear a guarantee on the same party."""
    targets: set[str] = set()
    for eid in ctx.children("party", party_id, "credit_enhancement"):
        if ctx.fact("credit_enhancement", eid, "provider_party_id") != party_id:
            raise MissingFact("credit_enhancement", eid, "provider_party_id")
        if ctx.fact("credit_enhancement", eid, "enhancement_type") != "guarantee":
            continue
        start = ctx.fact("credit_enhancement", eid, "effective_date")
        end = ctx.fact("credit_enhancement", eid, "end_date", default=None)
        if start <= ctx.as_of and (end is None or end > ctx.as_of):
            targets.add(ctx.fact("credit_enhancement", eid, "protected_party_id"))
    relationships = ctx.children("party", party_id, "party_relationship")
    active = []
    controls = set()
    for rid in relationships:
        if not is_effective(ctx, rid, ctx.as_of):
            continue
        source = ctx.parent("party_relationship", rid, "from_party")
        dest = ctx.parent("party_relationship", rid, "to_party")
        outgoing = source == party_id
        other = dest if outgoing else source
        kind = ctx.fact("party_relationship", rid, "relationship_type")
        active.append((rid, other, outgoing, kind))
        if outgoing and kind == "guarantees":
            targets.add(other)
    for rid, other, outgoing, kind in active:
        if other in targets and outgoing and kind in {"owns", "controls_votes"} and _attributes(ctx, rid, True):
            controls.add(other)
    for rid, other, outgoing, kind in active:
        if other not in targets or other in controls:
            continue
        if kind in {"commingled_with", "supplies_receipts_to"} and _attributes(ctx, rid, outgoing):
            raise MissingFact("party_relationship", rid, "interdependence_evidence")


def _attributed_party_ids(ctx: RuleContext, party_id: str) -> set[str]:
    """Return the related parties whose loans count against the borrower. A party counts once."""
    attributed: set[str] = set()
    for relationship_id in ctx.children("party", party_id, "party_relationship"):
        if not is_effective(ctx, relationship_id, ctx.as_of):
            continue
        from_party = ctx.parent("party_relationship", relationship_id, "from_party")
        to_party = ctx.parent("party_relationship", relationship_id, "to_party")
        outgoing = from_party == party_id
        other = to_party if outgoing else from_party
        # A party that is already attributed needs no more facts. This also keeps a second link from
        # counting the same exposure twice.
        if other == party_id or other in attributed:
            continue
        if ctx.fact("party_relationship", relationship_id, "relationship_type") == "guarantees":
            continue
        if _attributes(ctx, relationship_id, outgoing):
            attributed.add(other)
    return attributed


def _guarantee_liability(ctx: RuleContext, party_id: str, full_parties: set[str]) -> tuple[Decimal, set[str]]:
    """Count only documented, current, uniquely scoped guarantee liability."""
    candidates = ctx.children("party", party_id, "credit_enhancement")
    bare_targets = set()
    for rid in ctx.children("party", party_id, "party_relationship"):
        if (
            is_effective(ctx, rid, ctx.as_of)
            and ctx.fact("party_relationship", rid, "relationship_type") == "guarantees"
            and ctx.parent("party_relationship", rid, "from_party") == party_id
        ):
            bare_targets.add(ctx.parent("party_relationship", rid, "to_party"))
    seen: dict[str, tuple[str, Decimal]] = {}
    resolved_legacy = set()
    attributed_guarantors = set()
    total = ZERO
    included_total = ZERO
    for eid in candidates:
        if ctx.fact("credit_enhancement", eid, "provider_party_id") != party_id:
            raise MissingFact("credit_enhancement", eid, "provider_party_id")
        if ctx.fact("credit_enhancement", eid, "enhancement_type") != "guarantee":
            continue
        target = ctx.fact("credit_enhancement", eid, "protected_party_id")
        start = ctx.fact("credit_enhancement", eid, "effective_date")
        end = ctx.fact("credit_enhancement", eid, "end_date", default=None)
        if start > ctx.as_of or (end is not None and end <= ctx.as_of):
            continue
        request_id = ctx.parent("credit_enhancement", eid, "credit_request")
        basis = ctx.fact("credit_enhancement", eid, "coverage_base")
        try:
            if not isinstance(basis, dict):
                raise ValueError
            oid = basis["obligation_id"]
            outstanding = Decimal(basis["outstanding_amount"])
            if (
                not isinstance(oid, str)
                or not oid
                or not outstanding.is_finite()
                or outstanding < 0
                or date.fromisoformat(basis["as_of"]) != ctx.as_of
                or basis["provider_exposure_fact_id"] != ctx.facts_read[f"party:{party_id}:existing_exposure"]
                or type(basis["already_in_provider_exposure"]) is not bool
            ):
                raise ValueError
            if "protected_exposure_fact_id" in basis:
                ctx.fact("party", target, "existing_exposure")
                if basis["protected_exposure_fact_id"] != ctx.facts_read[f"party:{target}:existing_exposure"]:
                    raise ValueError
            amount = ctx.fact("credit_enhancement", eid, "covered_amount", default=None)
            pct = ctx.fact("credit_enhancement", eid, "covered_percent", default=None)
            if amount is None and pct is None:
                raise ValueError
            amount = Decimal(amount) if amount is not None else None
            pct = Decimal(pct) if pct is not None else None
            if (amount is not None and (not amount.is_finite() or amount < 0 or amount > outstanding)) or (
                pct is not None and (not pct.is_finite() or pct < 0 or pct > 1)
            ):
                raise ValueError
            calculated = (outstanding * pct).quantize(CENT, rounding=ROUND_DOWN) if pct is not None else amount
            if amount is not None and pct is not None and amount != calculated:
                raise ValueError
            liability = calculated
            if target in full_parties:
                ctx.fact("party", target, "existing_exposure")
                if (
                    basis.get("within_protected_exposure") is not True
                    or basis.get("protected_exposure_fact_id") != ctx.facts_read[f"party:{target}:existing_exposure"]
                ):
                    raise ValueError
        except (KeyError, ValueError, TypeError, InvalidOperation):
            raise MissingFact("credit_enhancement", eid, "coverage_base") from None
        proof = ctx.fact("credit_enhancement", eid, "same_terms_evidence", default=None)
        exception = False
        if isinstance(proof, dict) and all(
            isinstance(proof.get(k), str) and proof[k] for k in ("decision_reference", "terms_reference", "document_id")
        ):
            ctx.fact("party", target, "existing_exposure")
            exception = (
                proof.get("assessed_without_guarantee") is True
                and proof.get("same_basic_terms") is True
                and proof.get("as_of") == ctx.as_of.isoformat()
                and proof.get("protected_exposure_fact_id") == ctx.facts_read[f"party:{target}:existing_exposure"]
            )
        federal = ctx.fact("credit_enhancement", eid, "federal_exclusion_evidence", default=None)
        if isinstance(federal, dict):
            exception = exception or (
                all(isinstance(federal.get(k), str) and federal[k] for k in ("document_id", "authority_reference"))
                and federal.get("full_faith_and_credit") is True
                and federal.get("terms_compliance_established") is True
                and federal.get("unenforceability_evidence") is False
                and federal.get("covers_attributable_portion") is True
                and federal.get("as_of") == ctx.as_of.isoformat()
            )
        if target in bare_targets and basis.get("within_protected_exposure") is True:
            protected_total = ctx.fact("party", target, "existing_exposure")
            if (
                basis.get("protected_exposure_fact_id") == ctx.facts_read[f"party:{target}:existing_exposure"]
                and outstanding == protected_total
                and liability == outstanding
                and not exception
            ):
                resolved_legacy.add(target)
        if liability > 0 and not exception:
            attributed_guarantors.add(target)
        signature = (
            target,
            liability,
            basis["already_in_provider_exposure"],
            exception,
            basis.get("protected_exposure_fact_id"),
            basis.get("within_protected_exposure"),
            outstanding,
        )
        if request_id in seen and seen[request_id] != signature:
            raise MissingFact("credit_enhancement", eid, "overlapping_obligation")
        if request_id not in seen and not exception:
            if basis["already_in_provider_exposure"]:
                included_total += liability
            elif target not in full_parties:
                total += liability
        seen[request_id] = signature
    provider_exposure = ctx.fact("party", party_id, "existing_exposure")
    if included_total > provider_exposure:
        raise IncludedExposureConflict(party_id, included_total, provider_exposure)
    unresolved = bare_targets - resolved_legacy - full_parties
    if unresolved:
        raise MissingFact("party", sorted(unresolved)[0], "guarantee_liability")
    return total, attributed_guarantors


def _attributes(ctx: RuleContext, relationship_id: str, outgoing: bool) -> bool:
    """Say if one relationship row makes the loans of the other party count against the borrower."""
    kind = ctx.fact("party_relationship", relationship_id, "relationship_type")
    if kind == "commingled_with":
        # Commingled operations bind both parties, so the direction of the row does not matter.
        return True
    if not outgoing:
        return False
    if kind == "supplies_receipts_to":
        share = ctx.fact("party_relationship", relationship_id, "receipts_share_pct")
        meets = share >= _fraction(ctx.param("attribution_interdependence_pct"))
        if meets and ctx.binding_status() == "matched":
            raise ReceiptsEvidenceMissing(relationship_id)
        return meets
    if kind == "owns":
        # Either share can show control. Read the voting share only when the ownership share does not decide.
        ownership = ctx.fact("party_relationship", relationship_id, "ownership_pct", default=None)
        if ownership is not None and ownership >= _fraction(ctx.param("attribution_control_ownership_pct")):
            return True
        voting = ctx.fact("party_relationship", relationship_id, "voting_pct", default=None)
        if voting is not None and _voting_control(ctx, relationship_id, voting):
            return True
        if ownership is None:
            raise MissingFact("party_relationship", relationship_id, "ownership_pct")
        if (
            voting is None
            and ctx.fact("party_relationship", relationship_id, "control_condition_met", default=None) != "N"
        ):
            raise MissingFact("party_relationship", relationship_id, "voting_pct")
        return False
    if kind == "controls_votes":
        voting = ctx.fact("party_relationship", relationship_id, "voting_pct")
        return _voting_control(ctx, relationship_id, voting)
    return False


def _voting_control(ctx: RuleContext, relationship_id: str, voting: Decimal) -> bool:
    """Apply the second control test: a voting share at the threshold plus a listed control condition."""
    if voting < _fraction(ctx.param("attribution_control_voting_pct")):
        return False
    # An absent or Unknown control condition raises MissingFact, so the result is indeterminate (DT-1).
    return ctx.fact("party_relationship", relationship_id, "control_condition_met") == "Y"


def _share_of(base: Decimal, share: Any) -> Decimal:
    """Return a share of an amount in whole cents. Round down: a smaller limit is the safer limit."""
    return (Decimal(base) * _fraction(share)).quantize(CENT, rounding=ROUND_DOWN)


def _fraction(value: Any) -> Decimal:
    """Return a share as a fraction.

    The parameter files give a share in percent (15). The step file and the tests give it as a fraction
    (0.15). Both forms mean the same share, so the rule accepts both. No share parameter of this rule is
    1 percent or less, so a value of 1 or less is a fraction.
    """
    share = Decimal(value)
    return share / 100 if share > 1 else share


def _setting_evidence(row):
    return {
        key: getattr(row, key)
        for key in ("bundle_id", "key", "row_id", "source", "as_of", "start", "end", "unit", "selector")
    }

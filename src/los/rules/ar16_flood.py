"""AR-16 Flood (specification Part II, section 5; requirements 151 to 165).

| Condition                                                                    | Outcome                          |
| The collateral has no building and no mobile home on a permanent foundation  | no_structure                     |
| A structure exists and no flood determination is on file                     | determination_required           |
| The structure is not in a special flood hazard area (SFHA)                   | not_in_sfha                      |
| In an SFHA, and the community does not take part in the NFIP                 | in_sfha_no_nfip (notice only)    |
| In an SFHA, the community takes part, and an exemption applies               | exempt (notice only)             |
| In an SFHA, the community takes part, and no exemption applies               | designated_loan                  |

Exemptions (first match): state-owned property under approved self-insurance; a small loan (amount and term at or
below the parameters); each structure is detached from the primary residence and is not residential.

Required coverage: add the lesser of the NFIP limit and insurable value of each
unique covered building, then apply the outstanding principal cap once per loan.

Escrow of premiums: required for a designated loan on residential improved real estate (AR-02) or on a manufactured
home, unless (first match): business or agricultural purpose (AR-01); a subordinate lien with adequate senior
coverage; a policy that an association pays; a home equity line; a term of 12 months or less.

A private policy and its acceptance are checked at the closing gate, not here.

Subject: a collateral link. Reads: `has_structure`, `collateral_type`, `residential_units`, `state_owned_self_insured`
and `association_paid_flood_policy` of the collateral; `residential_use`, `detached_from_primary_residence` and
`insurable_value` of its structures; `determination_date`, `in_sfha` and `community_participates` of the latest flood
determination; the loan amount, `term_months` and `home_equity_line` of the credit request; `lien_position` and
`senior_lien_flood_coverage_adequate` of the link; the AR-01 and AR-02 results; the flood parameters and the NFIP
limit of the year of `ctx.as_of`.
"""

from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

from los.rules.base import INDETERMINATE, MissingFact, Result, RuleContext, rule
from los.rules.flood_escrow import assess_escrow
from los.spec import implements

NO_STRUCTURE = "no_structure"
DETERMINATION_REQUIRED = "determination_required"
NOT_IN_SFHA = "not_in_sfha"
IN_SFHA_NO_NFIP = "in_sfha_no_nfip"
DESIGNATED_LOAN = "designated_loan"
EXEMPT = "exempt"
OUTCOMES = (
    NO_STRUCTURE,
    DETERMINATION_REQUIRED,
    NOT_IN_SFHA,
    IN_SFHA_NO_NFIP,
    DESIGNATED_LOAN,
    EXEMPT,
    INDETERMINATE,
)

CITES = ("12 CFR 614.4930", "12 CFR 614.4932", "12 CFR 614.4935", "12 CFR 614.4940", "12 CFR 614.4955")
NON_CONSUMER_PURPOSES = ("agricultural", "business_commercial")
CENT = Decimal("0.01")  # Money has exactly 2 places (specification 0.3).


def _release_setting(ctx: RuleContext, key: str, *, unit: str, selector: str, value_type: str, day: date):
    setting = ctx.setting(key, unit=unit, selector=selector, value_type=value_type, as_of=day)
    if setting is None or ctx.binding_status() != "matched" or ctx.matched_release() != setting.bundle_id:
        raise MissingFact("setting", key, "verified_dated_row")
    return setting.value


def _setting_details(ctx: RuleContext) -> list[dict[str, str]]:
    return [
        {"key": x.key, "row_id": x.row_id, "bundle_id": x.bundle_id, "as_of": x.as_of, "source": x.source}
        for x in ctx.setting_reads
    ]


NON_RESIDENTIAL_BUILDING = "non_residential_building"


def _details(**values: Any) -> dict[str, Any]:
    """Give every key that gates, screens and reports read, so that no key is ever absent."""
    details: dict[str, Any] = {
        "required_coverage": "",
        "notice_required": False,
        "escrow_required": False,
        "escrow_exception": "",
        "escrow_notice_required": False,
        "escrow_notice_conditional": False,
        "escrow_policies": [],
        "exemption": "",
        "nfip_limit_key": "",
        "flood_determination_id": "",
        "buildings": [],
        "local_buildings": [],
        "balance_basis": "",
    }
    details.update(values)
    return details


def _latest_determination(ctx: RuleContext, collateral_id: str) -> str | None:
    """Return the flood determination with the latest date, or None when there is none."""
    determination_ids = ctx.children("collateral", collateral_id, "flood_determination")
    if len(determination_ids) <= 1:
        # One form needs no comparison, so the rule does not need its date.
        return determination_ids[0] if determination_ids else None
    latest_id, latest_date = None, None
    for determination_id in determination_ids:
        day = ctx.fact("flood_determination", determination_id, "determination_date")
        # On a tie, the later row in the stable order wins.
        if latest_date is None or day >= latest_date:
            latest_id, latest_date = determination_id, day
    return latest_id


def latest_determination_id(dated: list[tuple[str, Any]]) -> str | None:
    """Return the ID with the latest date from `(ID, determination date)` pairs in ID order, or None.

    The engine and the notices use this to find the form that holds the results of the rule. It never stops for a
    date that is not known: such a form counts as the earliest. On a tie, the later pair wins.
    """
    if not dated:
        return None
    ranked = [
        (isinstance(day, date), day if isinstance(day, date) else date.min, i) for i, (_, day) in enumerate(dated)
    ]
    return dated[max(ranked)[2]][0]


def _loan_amount(ctx: RuleContext, credit_request_id: str) -> Decimal:
    """The first of note, commitment, approved and requested amount that has a fact (architecture section 9)."""
    amount = ctx.fact("credit_request", credit_request_id, "note_amount", default=None)
    if amount is None:
        amount = ctx.fact("credit_request", credit_request_id, "commitment_amount", default=None)
    if amount is None:
        amount = ctx.fact("credit_request", credit_request_id, "approved_amount", default=None)
    if amount is None:
        amount = ctx.fact("credit_request", credit_request_id, "requested_amount")
    return amount


def _detached_non_residential(ctx: RuleContext, structure_id: str) -> bool:
    if ctx.fact("structure", structure_id, "residential_use") != "N":
        return False
    if ctx.fact("structure", structure_id, "detached_from_primary_residence", default=None) != "Y":
        return False
    return ctx.fact("structure", structure_id, "flood_detached_personal_use", default=None) == "Y"


def _exemption(ctx: RuleContext, collateral_id: str, credit_request_id: str) -> str:
    """Return the name of the first exemption that applies (12 CFR 614.4932), or an empty text."""
    if ctx.fact("collateral", collateral_id, "state_owned_self_insured", default=False) is True:
        return "state_owned_self_insured"
    if ctx.binding_status() == "legacy":
        amount_limit = ctx.param("flood_small_loan_amount")
        term_limit = ctx.param("flood_small_loan_term_months")
    else:
        when = ctx.fact("credit_request", credit_request_id, "flood_escrow_transaction_date", default=None)
        if when is not None and type(when) is not date:
            raise MissingFact("credit_request", credit_request_id, "flood_escrow_transaction_date")
        selection_day = when if when is not None else ctx.as_of
        amount_limit = _release_setting(
            ctx,
            "fzd.small_loan.original_principal",
            unit="USD",
            selector="origination_date",
            value_type="decimal",
            day=selection_day,
        )
        term_limit = 12 * _release_setting(
            ctx,
            "fzd.small_loan.original_term",
            unit="year",
            selector="origination_date",
            value_type="integer",
            day=selection_day,
        )
    if ctx.binding_status() != "legacy":
        if not isinstance(amount_limit, Decimal) or not amount_limit.is_finite() or amount_limit < 0:
            raise MissingFact("setting", "fzd.small_loan.original_principal", "validated_value")
        if type(term_limit) is not int or term_limit <= 0:
            raise MissingFact("setting", "fzd.small_loan.original_term", "validated_value")
    if _loan_amount(ctx, credit_request_id) <= amount_limit:
        if ctx.binding_status() != "legacy" and when is None:
            raise MissingFact("credit_request", credit_request_id, "flood_escrow_transaction_date")
        term_months = ctx.fact("credit_request", credit_request_id, "term_months")
        if term_months <= term_limit:
            original = ctx.fact("credit_request", credit_request_id, "note_amount", default=None)
            if original is None:
                raise MissingFact("credit_request", credit_request_id, "note_amount")
            return "small_loan"
    return ""


def _nfip_limit_key(units: int) -> str:
    """Choose the NFIP property type. The key names give the unit ranges of the FEMA table."""
    if 1 <= units <= 4:
        return "residential_1_4_building"
    if units >= 5:
        return "other_residential_building"
    return NON_RESIDENTIAL_BUILDING


def _coverage_balance(ctx: RuleContext, request_id: str) -> tuple[Decimal, str]:
    """Use observed outstanding principal, or an origination amount with its basis."""
    for name, amount in (
        (
            "outstanding_principal_balance",
            ctx.fact("credit_request", request_id, "outstanding_principal_balance", default=None),
        ),
        ("note_amount", ctx.fact("credit_request", request_id, "note_amount", default=None)),
        ("commitment_amount", ctx.fact("credit_request", request_id, "commitment_amount", default=None)),
        ("approved_amount", ctx.fact("credit_request", request_id, "approved_amount", default=None)),
        ("requested_amount", ctx.fact("credit_request", request_id, "requested_amount", default=None)),
    ):
        if amount is not None:
            if not isinstance(amount, Decimal) or amount < 0:
                raise MissingFact("credit_request", request_id, name)
            return amount, name
    raise MissingFact("credit_request", request_id, "outstanding_principal_balance")


def contents_scope(ctx: RuleContext, request_id: str, buildings: list[dict[str, Any]]) -> dict[str, str] | None:
    """Read one explicitly pledged contents category and its documented maximum."""
    record = ctx.fact("credit_request", request_id, "flood_contents_collateral", default=None)
    if record is None:
        if ctx.binding_status() != "legacy":
            adoption = ctx.policy_adoption(
                "lender.d12.fresh_determination", unit="none", selector="event_date", value_type="text"
            )
            if not (
                adoption.status == "before_adoption"
                and ctx.binding_status() == "matched"
                and adoption.bundle_id == ctx.matched_release()
            ):
                raise MissingFact("credit_request", request_id, "flood_contents_collateral")
        return None  # No contents amount is inferred from a policy.
    missing = MissingFact("credit_request", request_id, "flood_contents_collateral")
    if not isinstance(record, dict) or type(record.get("pledged")) is not bool:
        raise missing
    if record["pledged"] is False:
        if any(record.get(key) not in (None, "") for key in ("building_id", "nfip_limit", "insurable_value")):
            raise missing
        return None
    building = record.get("building_id")
    reference = record.get("reference")
    if not isinstance(reference, str) or not reference.strip() or not isinstance(building, str):
        raise missing
    if building not in {item["building_id"] for item in buildings if item["status"] == DESIGNATED_LOAN}:
        raise missing
    try:
        values = [Decimal(str(record[key])) for key in ("nfip_limit", "insurable_value")]
        if any(not item.is_finite() or item <= 0 or item != item.quantize(CENT) for item in values):
            raise missing
        if ctx.binding_status() != "legacy":
            selected_building = next(item for item in buildings if item["building_id"] == building)
            key = selected_building.get("nfip_limit_key")
            allowed_keys = {"residential_1_4_building", "other_residential_building", NON_RESIDENTIAL_BUILDING}
            before_adoption = False
            if key not in allowed_keys:
                adoption = ctx.policy_adoption(
                    "lender.d12.fresh_determination", unit="none", selector="event_date", value_type="text"
                )
                before_adoption = (
                    key is None
                    and adoption.status == "before_adoption"
                    and ctx.binding_status() == "matched"
                    and adoption.bundle_id == ctx.matched_release()
                )
                if not before_adoption:
                    raise missing
            table = _release_setting(
                ctx,
                "fzd.nfip.regular_program_maxima",
                unit="none",
                selector="event_date",
                value_type="table",
                day=ctx.as_of,
            )
            category = "nonresidential" if key == NON_RESIDENTIAL_BUILDING else "residential"
            rows = [
                row
                for row in table
                if row.get("coverage") == "contents" and (before_adoption or row.get("property") == category)
            ]
            if (before_adoption and not any(values[0] == Decimal(row["maximum_usd"]) for row in rows)) or (
                not before_adoption and (len(rows) != 1 or values[0] != Decimal(rows[0]["maximum_usd"]))
            ):
                raise missing
        cap = min(values).quantize(CENT)
    except (KeyError, InvalidOperation, StopIteration, TypeError, ValueError):
        raise missing from None
    return {"building_id": building, "cap": str(cap)}


def _structure_form(ctx: RuleContext, collateral_id: str, structure_id: str, single: bool) -> str | None:
    """Select the latest form for this structure, with a single-structure legacy bridge."""
    forms = ctx.children("collateral", collateral_id, "flood_determination")
    scoped, unscoped = [], []
    for form in forms:
        target = ctx.fact("flood_determination", form, "structure_id", default=None)
        if target == structure_id:
            scoped.append(form)
        elif target is None:
            unscoped.append(form)
    candidates = scoped or (unscoped if single else [])
    if not candidates:
        return None
    if len(candidates) == 1:
        return candidates[0]
    return latest_determination_id(
        [(form, ctx.fact("flood_determination", form, "determination_date")) for form in candidates]
    )


def _known_local_notice(ctx: RuleContext, collateral_id: str) -> bool:
    """Keep a known SFHA notice visible when another required fact is missing."""
    structures = [
        item
        for item in ctx.children("collateral", collateral_id, "structure")
        if ctx.fact("structure", item, "structure_kind", default=None) != "other"
    ]
    for form in ctx.children("collateral", collateral_id, "flood_determination"):
        target = ctx.fact("flood_determination", form, "structure_id", default=None)
        scoped = target in structures if target else len(structures) == 1
        if scoped and ctx.fact("flood_determination", form, "in_sfha", default=None) == "Y":
            return True
    return False


def _request_buildings(
    ctx: RuleContext, request_id: str, link_id: str
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Classify each unique building and retain its evidence for the loan total."""
    links = ctx.children("credit_request", request_id, "collateral_link") or [link_id]
    found: dict[str, dict[str, Any]] = {}
    local: list[dict[str, Any]] = []
    for current_link in sorted(set(links)):
        collateral_id = ctx.parent("collateral_link", current_link, "collateral")
        structures = [
            item
            for item in ctx.children("collateral", collateral_id, "structure")
            if ctx.fact("structure", item, "structure_kind", default=None) != "other"
        ]
        has_structure = ctx.fact("collateral", collateral_id, "has_structure")
        if has_structure == "N":
            if structures:
                raise MissingFact("collateral", collateral_id, "has_structure")
            continue
        if not structures:
            raise MissingFact("collateral", collateral_id, "child:structure")
        for structure_id in sorted(structures):
            building_id = ctx.fact("structure", structure_id, "physical_building_id", default=None) or structure_id
            units = ctx.fact("structure", structure_id, "residential_units", default=None)
            if units is None and len(structures) == 1:
                units = ctx.fact("collateral", collateral_id, "residential_units", default=None)
            form = _structure_form(ctx, collateral_id, structure_id, len(structures) == 1)
            status, cap, key, exemption = DETERMINATION_REQUIRED, None, "", ""
            if form:
                sfha = ctx.fact("flood_determination", form, "in_sfha")
                if sfha == "N":
                    status = NOT_IN_SFHA
                elif ctx.fact("flood_determination", form, "community_participates") == "N":
                    status = IN_SFHA_NO_NFIP
                else:
                    try:
                        exemption = _exemption(ctx, collateral_id, request_id)
                    except MissingFact:
                        if _detached_non_residential(ctx, structure_id):
                            exemption = "detached_non_residential_structure"
                        else:
                            raise
                    if not exemption and _detached_non_residential(ctx, structure_id):
                        exemption = "detached_non_residential_structure"
                    if exemption:
                        status = EXEMPT
                    else:
                        if type(units) is not int or units < 0:
                            raise MissingFact("structure", structure_id, "residential_units")
                        residential = ctx.fact("structure", structure_id, "residential_use")
                        key = _nfip_limit_key(units) if residential == "Y" else NON_RESIDENTIAL_BUILDING
                        if ctx.binding_status() == "legacy":
                            parameter = f"nfip_limit.{ctx.as_of.year}.{key}"
                            limit = ctx.param(parameter)  # check_rule_reads: ignore (annual table)
                        else:
                            table = _release_setting(
                                ctx,
                                "fzd.nfip.regular_program_maxima",
                                unit="none",
                                selector="event_date",
                                value_type="table",
                                day=ctx.as_of,
                            )
                            category = (
                                "single_family"
                                if residential == "Y" and units == 1
                                else "two_to_four_family"
                                if residential == "Y" and units <= 4
                                else "other_residential"
                                if residential == "Y"
                                else "nonresidential"
                            )
                            rows = [
                                row
                                for row in table
                                if row.get("coverage") == "building" and row.get("property") == category
                            ]
                            try:
                                if len(rows) != 1:
                                    raise ValueError("ambiguous NFIP limit")
                                limit = Decimal(rows[0]["maximum_usd"])
                                if not limit.is_finite() or limit <= 0:
                                    raise ValueError("invalid NFIP limit")
                            except (KeyError, TypeError, ValueError, InvalidOperation):
                                raise MissingFact("setting", "fzd.nfip.regular_program_maxima", "value") from None
                        if ctx.binding_status() != "legacy":
                            cap_policy = _release_setting(
                                ctx,
                                "policy.native.flood_cap_at_insurable_value",
                                unit="none",
                                selector="effective_date",
                                value_type="boolean",
                                day=ctx.as_of,
                            )
                            if cap_policy is not True:
                                raise MissingFact(
                                    "setting", "policy.native.flood_cap_at_insurable_value", "validated_value"
                                )
                        value = ctx.fact("structure", structure_id, "insurable_value")
                        if value <= 0:
                            raise MissingFact("structure", structure_id, "insurable_value")
                        cap = str(min(limit, value).quantize(CENT))
                        status = DESIGNATED_LOAN
            item = {
                "building_id": building_id,
                "structure_id": structure_id,
                "collateral_id": collateral_id,
                "determination_id": form,
                "residential_units": units,
                "status": status,
                "cap": cap,
                "nfip_limit_key": key,
                "exemption": exemption,
                "link_id": current_link,
                "link_ids": [current_link],
            }
            if current_link == link_id:
                local.append(dict(item))
            previous = found.get(building_id)
            if previous is not None:
                if any(
                    previous[k] != item[k]
                    for k in ("residential_units", "status", "cap", "nfip_limit_key", "exemption")
                ):
                    raise MissingFact("structure", structure_id, "physical_building_id")
                if current_link not in previous["link_ids"]:
                    previous["link_ids"].append(current_link)
                continue
            found[building_id] = item
    return [found[key] for key in sorted(found)], local


def _order_forms(ctx: RuleContext, request_id: str, fallback_link: str) -> list[tuple[str, str]] | None:
    """Find current request-scoped building and form identities without needing coverage limits."""
    identified: dict[str, str] = {}
    links = ctx.children("credit_request", request_id, "collateral_link") or [fallback_link]
    for link in sorted(set(links)):
        collateral = ctx.parent("collateral_link", link, "collateral")
        structures = [
            s
            for s in ctx.children("collateral", collateral, "structure")
            if ctx.fact("structure", s, "structure_kind", default=None) != "other"
        ]
        if ctx.fact("collateral", collateral, "has_structure") == "N":
            if structures:
                return None
            continue
        if not structures:
            return None
        for structure in structures:
            building = ctx.fact("structure", structure, "physical_building_id", default=None) or structure
            form = _structure_form(ctx, collateral, structure, len(structures) == 1)
            if not isinstance(building, str) or not building or not isinstance(form, str) or not form:
                return None
            if building in identified and identified[building] != form:
                return None
            identified[building] = form
    return sorted(identified.items()) if identified else None


@rule("AR-16", subject="collateral_link", depends_on=("AR-01", "AR-02"), outcomes=OUTCOMES, version="3")
@implements("AR-16", "151", "156", "157", "159", "160", "164")
def flood(ctx: RuleContext, collateral_link_id: str) -> Result:
    """Keep the property assessment visible while holding unproved origination evidence."""
    result = _flood_assessment(ctx, collateral_link_id)
    if ctx.binding_status() == "legacy":
        return result
    details = dict(result.details)
    if result.outcome == NO_STRUCTURE:
        return result
    adoption = ctx.policy_adoption(
        "lender.d12.fresh_determination", unit="none", selector="event_date", value_type="text"
    )
    policy = adoption.selected if adoption.status == "active" else None
    before_adoption = (
        adoption.status == "before_adoption"
        and ctx.binding_status() == "matched"
        and ctx.matched_release() == adoption.bundle_id
    )
    missing = list(result.missing_facts)
    request = ctx.parent("collateral_link", collateral_link_id, "credit_request")
    try:
        forms = _order_forms(ctx, request, collateral_link_id)
    except MissingFact:
        forms = None
    if forms and not before_adoption:
        completed = [ctx.flood_completion_date(request, building_id, form_id) for building_id, form_id in forms]
        if all(type(day) is date for day in completed):
            completed_adoption = ctx.policy_adoption(
                "lender.d12.fresh_determination",
                unit="none",
                selector="event_date",
                value_type="text",
                as_of=max(completed),
            )
            before_adoption = (
                completed_adoption.status == "before_adoption"
                and ctx.binding_status() == "matched"
                and completed_adoption.bundle_id == ctx.matched_release()
            )
    for key, expected in (
        ("lender.d12.building_contents_allocations", "separate documented building and pledged contents"),
        ("lender.d12.disputed_policy_review", "qualified reviewer for disputed private or mutual aid policy"),
        ("lender.d12.mandatory_acceptance", "preserve mandatory acceptance rights"),
    ):
        policy_adoption = ctx.policy_adoption(key, unit="none", selector="event_date", value_type="text")
        matched_policy = ctx.binding_status() == "matched" and policy_adoption.bundle_id == ctx.matched_release()
        if not matched_policy or (
            policy_adoption.status != "before_adoption"
            and (
                policy_adoption.status != "active"
                or policy_adoption.selected is None
                or policy_adoption.selected.bundle_id != ctx.matched_release()
                or policy_adoption.selected.value != expected
            )
        ):
            missing.append(f"setting:{key}:verified_dated_row")
    proofs = []
    if forms:
        for building_id, form_id in forms:
            proof = ctx.flood_order_evidence(request, building_id, form_id)
            if proof is None:
                break
            proofs.append(proof)
    proved = bool(forms and len(proofs) == len(forms))
    if not proved and not before_adoption:
        missing.append(f"credit_request:{request}:flood_determination_origination_occurrence")
    if not before_adoption and (
        policy is None
        or ctx.binding_status() != "matched"
        or ctx.matched_release() != policy.bundle_id
        or policy.value != "fresh per supported origination"
    ):
        missing.append("setting:lender.d12.fresh_determination:verified_dated_row")
    legal = ctx.setting("fzd.coverage_minimum", unit="none", selector="event_date", value_type="object")
    if (
        legal is None
        or ctx.binding_status() != "matched"
        or ctx.matched_release() != legal.bundle_id
        or legal.value
        != {
            "amount": "lesser of outstanding principal and maximum available NFIP coverage for the particular property",
            "condition": "covered building or mobile home in a special flood hazard area "
            "where flood insurance is available",
        }
    ):
        missing.append("setting:fzd.coverage_minimum:verified_dated_row")
    details["setting_evidence"] = _setting_details(ctx)
    details["property_assessment"] = result.outcome
    details["origination_proof"] = "recorded" if proved else ("before_adoption" if before_adoption else "review")
    if proved:
        details["flood_order_evidence"] = [
            {
                "event_id": p["event_id"],
                "deadline_id": p["deadline_id"],
                "trigger_event_id": p["trigger_event_id"],
                "completion_event_id": p["completion_event_id"],
                "credit_request_id": p["credit_request_id"],
                "physical_building_id": p["physical_building_id"],
                "flood_determination_id": p["flood_determination_id"],
                "recorded_at": p["recorded_at"],
            }
            for p in proofs
        ]
    if not missing and result.outcome != INDETERMINATE:
        return Result(result.outcome, details=details, rationale=result.rationale, cites=result.cites)
    return Result(
        INDETERMINATE,
        details=details,
        rationale=result.rationale + " The origination or dated coverage evidence needs review.",
        cites=result.cites,
        missing_facts=tuple(dict.fromkeys(missing)),
    )


def _flood_assessment(ctx: RuleContext, collateral_link_id: str) -> Result:
    collateral_id = ctx.parent("collateral_link", collateral_link_id, "collateral")
    request_id = ctx.parent("collateral_link", collateral_link_id, "credit_request")
    try:
        buildings, local = _request_buildings(ctx, request_id, collateral_link_id)
    except MissingFact as missing:
        return Result(
            INDETERMINATE,
            details=_details(
                notice_required=_known_local_notice(ctx, collateral_id),
                escrow_required="Unknown",
                escrow_notice_required="Unknown",
            ),
            rationale=f"The flood coverage needs review: {missing.reference} is not known.",
            cites=CITES,
            missing_facts=(missing.reference,),
        )
    if not local and ctx.fact("collateral", collateral_id, "has_structure") == "N":
        return Result(
            NO_STRUCTURE,
            details=_details(buildings=buildings, local_buildings=local),
            rationale="The collateral has no building and no mobile home, so the flood rules do not apply.",
            cites=CITES,
        )
    if any(item["status"] == DETERMINATION_REQUIRED for item in buildings):
        return Result(
            DETERMINATION_REQUIRED,
            details=_details(
                buildings=buildings,
                local_buildings=local,
                notice_required=any(item["status"] in {IN_SFHA_NO_NFIP, EXEMPT, DESIGNATED_LOAN} for item in local),
                escrow_required="Unknown",
                escrow_notice_required="Unknown",
            ),
            rationale="A building needs a matching flood determination before the loan is made.",
            cites=CITES,
        )
    designated = [item for item in local if item["status"] == DESIGNATED_LOAN]
    notice = any(item["status"] in {IN_SFHA_NO_NFIP, EXEMPT, DESIGNATED_LOAN} for item in local)
    first = local[0] if local else None
    if not designated and not notice:
        return Result(
            NOT_IN_SFHA,
            details=_details(
                buildings=buildings,
                local_buildings=local,
                flood_determination_id=first["determination_id"] if first else "",
            ),
            rationale="The structure is not in a special flood hazard area, so flood insurance is not required.",
            cites=CITES,
        )
    if not designated and any(item["status"] == IN_SFHA_NO_NFIP for item in local):
        return Result(
            IN_SFHA_NO_NFIP,
            details=_details(
                buildings=buildings,
                local_buildings=local,
                notice_required=True,
                flood_determination_id=first["determination_id"],
            ),
            rationale="The structure is in a special flood hazard area, but the community does not take part in "
            "the NFIP. Send the flood notice; no insurance is required.",
            cites=CITES,
        )
    if not designated:
        exemption = next(item["exemption"] for item in local if item["status"] == EXEMPT)
        return Result(
            EXEMPT,
            details=_details(
                buildings=buildings,
                local_buildings=local,
                notice_required=True,
                exemption=exemption,
                flood_determination_id=first["determination_id"],
            ),
            rationale=f"The structure is in a special flood hazard area, but the exemption {exemption} applies. "
            "Send the flood notice; no insurance is required.",
            cites=CITES,
        )
    try:
        balance, balance_basis = _coverage_balance(ctx, request_id)
        contents_unknown = (
            ctx.binding_status() != "legacy"
            and ctx.fact("credit_request", request_id, "flood_contents_collateral", default=None) is None
        )
        try:
            contents = contents_scope(ctx, request_id, buildings)
        except MissingFact:
            adoption = ctx.policy_adoption(
                "lender.d12.fresh_determination", unit="none", selector="event_date", value_type="text"
            )
            if not (
                ctx.fact("credit_request", request_id, "flood_contents_collateral", default=None) is None
                and adoption.status == "before_adoption"
                and ctx.binding_status() == "matched"
                and adoption.bundle_id == ctx.matched_release()
            ):
                raise
            contents = None
            contents_unknown = True
    except MissingFact as missing:
        return Result(
            INDETERMINATE,
            details=_details(
                buildings=buildings,
                local_buildings=local,
                notice_required=True,
                escrow_required="Unknown",
                escrow_notice_required="Unknown",
            ),
            rationale=f"The flood coverage needs review: {missing.reference} is not known.",
            cites=CITES,
            missing_facts=(missing.reference,),
        )
    total = sum((Decimal(item["cap"]) for item in buildings if item["status"] == DESIGNATED_LOAN), Decimal(0))
    if contents:
        total += Decimal(contents["cap"])
    required_text = str(min(balance, total).quantize(CENT))
    limit_key = ",".join(sorted({item["nfip_limit_key"] for item in designated}))
    escrow = assess_escrow(ctx, request_id, collateral_link_id, collateral_id, local, buildings, Decimal(required_text))
    bases = [basis for item in escrow.policies for basis in item["exception_bases"]]
    legacy = {
        "business_agricultural": "business_or_agricultural_purpose",
        "short_term": "term_12_months_or_less",
        "subordinate_senior_coverage": "subordinate_lien_senior_coverage",
    }
    escrow_exception = legacy.get(bases[0], bases[0]) if bases and escrow.required is False else ""
    details = _details(
        required_coverage=required_text,
        balance_basis=balance_basis,
        buildings=buildings,
        local_buildings=local,
        notice_required=True,
        escrow_required=escrow.required,
        escrow_notice_required=escrow.notice,
        escrow_notice_conditional=escrow.conditional,
        escrow_policies=escrow.policies,
        escrow_exception=escrow_exception,
        nfip_limit_key=limit_key,
        flood_determination_id=designated[0]["determination_id"],
    )
    if contents:
        details["contents"] = contents
    elif contents_unknown:
        details["contents_scope"] = "unknown"
    if escrow.missing:
        return Result(
            INDETERMINATE,
            details=details,
            rationale=f"The loan needs flood coverage of {required_text}, but flood escrow needs review.",
            cites=CITES,
            missing_facts=escrow.missing,
        )
    escrow_text = (
        "Escrow of the premiums is required."
        if escrow.required is True
        else f"Escrow is not required ({escrow_exception or 'not residential property or a mobile home'})."
    )
    return Result(
        DESIGNATED_LOAN,
        details=details,
        rationale=f"The structure is in a special flood hazard area and the community takes part in the NFIP. "
        f"Flood insurance of at least {required_text} must be in force before the loan is made. {escrow_text}",
        cites=CITES,
    )

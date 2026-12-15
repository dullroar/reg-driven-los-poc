"""AR-22: general ATR evidence and the small-creditor portfolio QM test."""

from contextlib import suppress
from datetime import date
from decimal import Decimal, InvalidOperation

from los.calc.dti import calculate
from los.rules.base import INDETERMINATE, MissingFact, Result, RuleContext, evaluate, rule
from los.spec import implements

CITES = ("12 CFR 1026.43", "12 CFR 1026.35(b)(2)(iii)")
TIERS = {
    2026: (Decimal("137958"), Decimal("82775"), Decimal("27592"), Decimal("17245"), Decimal("4139"), Decimal("1380")),
    2027: (Decimal("143215"), Decimal("85929"), Decimal("28643"), Decimal("17902"), Decimal("4296"), Decimal("1432")),
}
ASSETS = {2024: Decimal("2717000000"), 2025: Decimal("2785000000")}


def number(value):
    if isinstance(value, (bool, float)):
        raise ValueError("Invalid decimal")
    value = Decimal(str(value))
    if not value.is_finite() or value < 0:
        raise ValueError("Invalid decimal")
    return value


def balloon_payment_consistent(basis, terms):
    """A recorded maximum must include the first regular payment."""
    if basis.get("type") != "balloon" or terms.get("payment_frequency") != "monthly":
        return True
    try:
        return number(basis["scheduled_max_payment"]) >= number(terms["payment_amount"])
    except (KeyError, TypeError, ValueError, InvalidOperation):
        return False


def points_and_fees(year, note, total, fees, tiers=None, percentages=None):
    a, b, c, d, fixed_b, fixed_d = (tiers or TIERS)[year]
    note, total, fees = number(note), number(total), number(fees)
    p_a, p_c, p_e = percentages or (Decimal(".03"), Decimal(".05"), Decimal(".08"))
    tier, limit = next(
        (name, limit)
        for condition, name, limit in (
            (note >= a, "A", total * p_a),
            (note >= b, "B", fixed_b),
            (note >= c, "C", total * p_c),
            (note >= d, "D", fixed_d),
            (True, "E", total * p_e),
        )
        if condition
    )
    return {"tier": tier, "limit": limit, "passes": fees <= limit}


def eligible_years(application, consummation):
    years = [consummation.year - 1]
    if application < date(consummation.year, 4, 1):
        years.append(consummation.year - 2)
    return years


def asset_test(application, consummation, assets, limits=None):
    limits = ASSETS if limits is None else limits
    checks = [
        number(assets[str(y)] if str(y) in assets else assets[y]) < limits[y]
        if (str(y) in assets or y in assets) and y in limits
        else None
        for y in eligible_years(application, consummation)
    ]
    return True if True in checks else None if None in checks else False


def qm_presumption(apr, apor, threshold=Decimal("3.5")):
    return "rebuttable_presumption" if number(apr) - number(apor) >= threshold else "safe_harbor"


def portfolio_transfer(consummation, transfer, *, small_creditor=False, regulatory_action=False, merger=False):
    if transfer < consummation:
        raise ValueError("Transfer predates consummation")
    try:
        anniversary = consummation.replace(year=consummation.year + 3)
    except ValueError:
        anniversary = consummation.replace(year=consummation.year + 3, day=28)
    return transfer >= anniversary or small_creditor or regulatory_action or merger


def assess_coverage(ctx: RuleContext, request_id: str) -> Result:
    """Assess current purpose, security and statutory exclusions before ATR evidence."""
    purpose = ctx.raw_outcome("AR-01", request_id).outcome
    if purpose == INDETERMINATE:
        purpose = evaluate("AR-01", ctx, request_id).outcome

    def result(scope, reason):
        return Result(
            "indeterminate" if scope == "unresolved" else scope, details={"scope": scope}, rationale=reason, cites=CITES
        )

    if purpose in ("agricultural", "business_commercial"):
        return result("not_applicable", "The primary purpose is not consumer credit.")
    links = ctx.children("credit_request", request_id, "collateral_link")
    if not links:
        return result("not_applicable", "The credit request has no linked collateral.")
    dwelling, unknown = False, False
    for link in links:
        collateral = ctx.parent("collateral_link", link, "collateral")
        kind = ctx.fact("collateral", collateral, "collateral_type", default=None)
        units = ctx.fact("collateral", collateral, "residential_units", default=None)
        has_structure = ctx.fact("collateral", collateral, "has_structure", default=None)
        structures = ctx.children("collateral", collateral, "structure")
        residential_building = False
        dwelling_building = False
        for structure in structures:
            structure_kind = ctx.fact("structure", structure, "structure_kind", default=None)
            use = ctx.fact("structure", structure, "residential_use", default=None)
            count = ctx.fact("structure", structure, "residential_units", default=None)
            if structure_kind == "building" and use == "Y":
                residential_building = True
                if type(count) is int and 1 <= count <= 4:
                    dwelling_building = True
        if has_structure == "N":
            if kind in ("dwelling_1_4", "manufactured_home") or residential_building:
                unknown = True
            continue
        if dwelling_building:
            dwelling = True
        if kind in ("dwelling_1_4", "manufactured_home") and (units is None or type(units) is int and 1 <= units <= 4):
            dwelling = True
        elif (
            kind
            in (
                "unimproved_land",
                "equipment",
                "livestock",
                "crops",
                "inventory",
                "receivables",
                "securities",
                "government_guarantee",
                "stock_in_institution",
                "vehicle",
            )
            or type(units) is int
            and (units == 0 or units > 4)
        ):
            continue
        else:
            unknown = True
    if not dwelling:
        return result(
            "unresolved" if unknown else "not_applicable",
            "Dwelling security is unresolved." if unknown else "No linked collateral is a dwelling.",
        )
    if purpose != "consumer":
        return result("unresolved", "The primary purpose is unresolved.")
    scope_evidence = ctx.fact("credit_request", request_id, "atr_scope_evidence", default=None)
    permanent_phase = False
    if scope_evidence is not None:
        from los.rules.atr_evidence_scope import current_scope

        if not isinstance(scope_evidence, dict) or not current_scope(ctx, request_id, scope_evidence):
            return result("unresolved", "The documented scope assessment is stale or invalid.")
        exclusion = scope_evidence.get("exclusion")
        if exclusion in (
            "timeshare",
            "housing_finance_agency",
            "nonprofit_or_community_program",
            "emergency_stabilization_program",
        ):
            return result("not_applicable", "The documented transaction is exempt from ATR.")
        if exclusion == "construction_permanent_phase":
            permanent_phase = True
        elif exclusion not in (None, "none"):
            return result("unresolved", "The documented scope assessment is unsupported.")
    if (
        ctx.fact("credit_request", request_id, "home_equity_line", default=False) is True
        or ctx.fact("credit_request", request_id, "reverse_mortgage", default=False) is True
    ):
        return result("not_applicable", "The transaction is exempt from ATR.")
    bridge = ctx.fact("credit_request", request_id, "bridge_loan", default=False)
    construction = ctx.fact("credit_request", request_id, "initial_construction_of_dwelling", default=False)
    if bridge is True or (construction is True and not permanent_phase):
        term = ctx.fact("credit_request", request_id, "term_months", default=None)
        if type(term) is not int:
            return result("unresolved", "The initial temporary or construction term is missing.")
        if term <= 12:
            return result("not_applicable", "The initial temporary or construction phase is exempt.")
    return result("covered", "Consumer credit is secured by a dwelling.")


def _qm(ctx, qm, dti, request_id=None):
    try:
        app = date.fromisoformat(qm["application_date"])
        closing = date.fromisoformat(qm["consummation_date"])
        if app > closing:
            raise ValueError("Invalid chronology")
        flags = [
            qm[k]
            for k in ("negative_amortization", "interest_only", "balloon", "substantially_equal", "forward_commitment")
        ]
        if any(type(x) is not bool for x in flags):
            raise ValueError("Product flags unresolved")
        binding = ctx.binding_status()
        if binding == "review":
            raise ValueError("Release binding unresolved")
        if binding == "matched":
            term = ctx.setting(
                "atr.qm.portfolio.maximum_term_months",
                unit="month",
                selector="event_date",
                value_type="integer",
                as_of=closing,
            )
            if term is None or type(term.value) is not int or term.value <= 0:
                raise ValueError("Term source unavailable")
            term_limit = term.value
        else:
            term_limit = ctx.param("qm_portfolio_max_term_months")
        if any(flags[:3]) or not flags[3] or number(qm["term_months"]) > term_limit:
            return "non_qm", None, None
        if flags[4]:
            if type(qm.get("acquirer_small_creditor")) is not bool:
                raise ValueError("Acquirer status unresolved")
            if not qm["acquirer_small_creditor"]:
                return "non_qm", None, None
        if app.year != closing.year:
            raise ValueError("Points and fees year requires review")
        annual = ctx.dated(closing)
        if binding == "matched":
            amounts = annual.setting(
                "atr.qm.annual_amounts", unit="none", selector="consummation_date", value_type="object"
            )
            fee_rows = annual.setting(
                "atr.qm.points_fees_tiers", unit="none", selector="consummation_date", value_type="table"
            )
            if (
                amounts is None
                or fee_rows is None
                or not isinstance(amounts.value, dict)
                or not isinstance(fee_rows.value, list)
            ):
                raise ValueError("Applicable fee tiers unavailable")
            rows = fee_rows.value
            expected = [
                ("high", "none", "percent"),
                ("middle", "high", "USD"),
                ("five_percent", "middle", "percent"),
                ("low", "five_percent", "USD"),
                ("zero", "low", "percent"),
            ]
            if (
                len(rows) != 5
                or any(not isinstance(row, dict) for row in rows)
                or any(
                    (r.get("minimum"), r.get("maximum"), r.get("limit_kind")) != expected[i] for i, r in enumerate(rows)
                )
                or rows[1].get("limit") != "middle_fee"
                or rows[3].get("limit") != "low_fee"
            ):
                raise ValueError("Unsupported fee tier structure")
            tier_values = tuple(
                number(amounts.value[k]) for k in ("high", "middle", "five_percent", "low", "middle_fee", "low_fee")
            )
            percentages = tuple(number(rows[i]["limit"]) / 100 for i in (0, 2, 4))
            if any(value > 1 for value in percentages):
                raise ValueError("Invalid fee percentage")
            if not (tier_values[0] > tier_values[1] > tier_values[2] > tier_values[3] > 0):
                raise ValueError("Invalid fee tiers")
        else:
            tier_values = tuple(
                map(
                    number,
                    (
                        annual.param("qm_points_fees_tier_a_min"),
                        annual.param("qm_points_fees_tier_b_min"),
                        annual.param("qm_points_fees_tier_c_min"),
                        annual.param("qm_points_fees_tier_d_min"),
                        annual.param("qm_points_fees_tier_b_limit"),
                        annual.param("qm_points_fees_tier_d_limit"),
                    ),
                )
            )
            ctx.params_read.update(annual.params_read)
            percentages = tuple(
                number(value) / 100
                for value in (
                    annual.param("qm_points_fees_tier_a_pct"),
                    annual.param("qm_points_fees_tier_c_pct"),
                    annual.param("qm_points_fees_tier_e_pct"),
                )
            )
            ctx.params_read.update(annual.params_read)
        if not points_and_fees(
            closing.year,
            qm["note_amount"],
            qm["total_loan_amount"],
            qm["points_and_fees"],
            {closing.year: tier_values},
            percentages,
        )["passes"]:
            return "non_qm", None, None
        limits = {}
        for year in eligible_years(app, closing):
            annual_asset = ctx.dated(date(year + 1, 1, 1))
            if binding == "matched":
                if year == closing.year - 1:
                    selected = ctx.setting(
                        "atr.qm.small_creditor.asset_threshold",
                        unit="USD",
                        selector="consummation_date",
                        value_type="decimal",
                        as_of=closing,
                    )
                    if selected is not None:
                        limits[year] = number(selected.value)
                else:
                    grace = ctx.setting(
                        "atr.qm.small_creditor.asset_threshold.grace",
                        unit="none",
                        selector="consummation_date",
                        value_type="object",
                        as_of=closing,
                    )
                    if grace is not None:
                        terms = grace.value
                        if (
                            date.fromisoformat(terms["consummation_start"])
                            <= closing
                            < date.fromisoformat(terms["consummation_end"])
                            and app < date.fromisoformat(terms["application_before"])
                            and date.fromisoformat(terms["assets_as_of"]) == date(year, 12, 31)
                        ):
                            limits[year] = number(terms["threshold_usd"])
            else:
                with suppress(MissingFact):
                    limits[year] = number(annual_asset.param("qm_small_creditor_asset_threshold"))
            ctx.params_read.update(
                {f"{name}.{year + 1}": version for name, version in annual_asset.params_read.items()}
            )
        asset = asset_test(app, closing, qm["assets_by_year"], limits)
        counts = qm["transferred_counts_by_year"]
        checks = [counts.get(str(y), counts.get(y)) for y in eligible_years(app, closing)]
        if any(type(x) is not int or x < 0 for x in checks if x is not None):
            raise ValueError("Invalid count")
        if binding == "matched":
            selected = ctx.setting(
                "atr.qm.small_creditor.transfer_count",
                unit="count",
                selector="event_date",
                value_type="integer",
                as_of=closing,
            )
            if selected is None:
                raise ValueError("Transfer count source unavailable")
            count_limit = selected.value
        else:
            count_limit = int(ctx.param("qm_small_creditor_transfer_count_max"))
        count = True if any(x is not None and x <= count_limit for x in checks) else None if None in checks else False
        if asset is False or count is False:
            return "non_qm", None, None
        if asset is None or count is None:
            raise ValueError("Small creditor test unresolved")
        loan = dict(dti["loan"])
        loan.update(
            type="amortizing", introductory_rate=qm["five_year_max_rate"], fully_indexed_rate=qm["five_year_max_rate"]
        )
        qm_dti = calculate({**dti, "loan": loan})
        if qm_dti["status"] != "complete":
            raise ValueError("QM underwriting inputs unresolved")
        if binding == "matched":
            if not request_id:
                raise ValueError("Pricing scope unavailable")
            prices = []
            for pricing_id in ctx.children("credit_request", request_id, "pricing_terms"):
                day = ctx.fact("pricing_terms", pricing_id, "rate_set_date", default=None)
                if isinstance(day, date) and day <= closing and day <= ctx.as_of:
                    prices.append((day, pricing_id))
            if not prices:
                raise ValueError("Pricing source unavailable")
            rate_date = max(day for day, _ in prices)
            ids = [pricing_id for day, pricing_id in prices if day == rate_date]
            if len(ids) != 1:
                raise ValueError("Pricing source ambiguous")
            pricing_id = ids[0]
            apr = ctx.fact("pricing_terms", pricing_id, "apr", default=None)
            apor = ctx.fact("pricing_terms", pricing_id, "apor", default=None)
            if apr is None or apor is None or number(apr) != number(qm["apr"]) or number(apor) != number(qm["apor"]):
                raise ValueError("Pricing evidence changed")
            rate_type = ctx.fact("pricing_terms", pricing_id, "rate_type", default=None)
            months = ctx.fact("pricing_terms", pricing_id, "apor_comparable_term_months", default=None)
            term = ctx.fact("pricing_terms", pricing_id, "apor_term_used", default=None)
            table_date = ctx.fact("pricing_terms", pricing_id, "apor_table_date", default=None)
            if (
                not isinstance(table_date, date)
                or table_date > rate_date
                or (rate_date - table_date).days > 7
                or months != ctx.fact("credit_request", request_id, "term_months", default=None)
                or not ctx.hpml_apor_matches(rate_type, months, rate_date, term, table_date, apor)
            ):
                raise ValueError("Comparable APOR unavailable")
            selected = ctx.setting(
                "atr.qm.small_creditor.higher_priced_spread",
                unit="percentage_point",
                selector="rate_set_date",
                value_type="decimal",
                as_of=rate_date,
            )
            if selected is None:
                raise ValueError("Spread source unavailable")
            threshold = number(selected.value)
        else:
            threshold = number(ctx.param("qm_portfolio_hpct_spread"))
        return "qualified", qm_presumption(qm["apr"], qm["apor"], threshold), qm_dti
    except (KeyError, TypeError, ValueError, InvalidOperation, MissingFact):
        return "unresolved", None, None


def _portfolio_policy_hold(ctx, closing):
    """Check the dated QM policy without treating it as underwriting evidence."""
    if ctx.binding_status() == "legacy":
        return ()
    key = "policy.native.qualified_mortgage_lending"
    selected = ctx.setting(key, unit="none", selector="effective_date", value_type="boolean", as_of=closing)
    missing = []
    if (
        ctx.binding_status() != "matched"
        or selected is None
        or selected.bundle_id != ctx.matched_release()
        or selected.value is not True
    ):
        missing.append(f"setting:{key}:verified_dated_row")
    key = "lender.d17.documented_portfolio_qm"
    adoption = ctx.policy_adoption(key, unit="none", selector="event_date", value_type="text", as_of=closing)
    if not (
        adoption.bundle_id == ctx.matched_release()
        and (
            adoption.status == "before_adoption"
            or adoption.status == "active"
            and adoption.selected is not None
            and adoption.selected.value == "only when documented and supported"
        )
    ):
        missing.append(f"setting:{key}:verified_dated_policy")
    return tuple(missing)


@rule(
    "AR-22",
    subject="credit_request",
    depends_on=("AR-01",),
    version="2",
    outcomes=("not_applicable", "indeterminate", "qualified_mortgage", "non_qm"),
)
@implements("AR-22")
def ability_to_repay(ctx: RuleContext, request_id: str) -> Result:
    coverage = assess_coverage(ctx, request_id)
    details = {
        "scope": coverage.details["scope"],
        "factors": {},
        "missing": [],
        "qm_status": "unresolved",
        "presumption": None,
        "general_atr_complete": False,
    }
    if coverage.outcome != "covered":
        return Result(coverage.outcome, details=details, rationale=coverage.rationale, cites=CITES)
    evidence = ctx.fact("credit_request", request_id, "atr_evidence", default=None)
    from los.rules.atr_evidence_scope import current

    if not isinstance(evidence, dict) or not current(ctx, request_id, evidence):
        details["missing"] = ["current documented ATR evidence"]
        return Result(
            INDETERMINATE, details=details, rationale="Current documented ATR evidence is missing.", cites=CITES
        )
    dti = evidence.get("dti", {})
    calculated = calculate(dti)
    factors = evidence.get("factors", {})
    required = ("employment", "simultaneous_loan", "mortgage_obligations", "credit_history")
    missing = [name for name in required if factors.get(name) not in ("verified", "not_applicable")]
    if calculated["status"] != "complete":
        missing.append("verified income, debts and covered payment")
    if not balloon_payment_consistent(dti.get("loan") or {}, evidence.get("terms") or {}):
        missing.append("balloon payment maximum consistent with the first payment")
    if any(
        item.get("exclusion_reason") is None
        and (type(item.get("securing_dwelling_value", False)) is not bool or item.get("securing_dwelling_value"))
        for item in calculated["income_components"]
    ):
        missing.append("eligible income or assets excluding the securing dwelling value")
    details.update(
        factors=factors,
        missing=missing,
        general_atr_complete=not missing,
        repayment_conclusion=evidence.get("conclusion"),
        dti=calculated,
    )
    status, presumption, qm_dti = _qm(ctx, evidence.get("qm", {}), dti, request_id)
    policy_hold = ()
    if status == "qualified":
        try:
            closing = date.fromisoformat(evidence["qm"]["consummation_date"])
            policy_hold = _portfolio_policy_hold(ctx, closing)
        except (KeyError, TypeError, ValueError):
            policy_hold = ("portfolio_qm:policy_date",)
        if policy_hold:
            status, presumption = "unresolved", None
            details["portfolio_qm_policy_status"] = "review"
    details.update(qm_status=status, presumption=presumption, qm_dti=qm_dti)
    outcome = (
        INDETERMINATE
        if missing or status == "unresolved"
        else "qualified_mortgage"
        if status == "qualified"
        else "non_qm"
    )
    return Result(
        outcome,
        details=details,
        rationale=(
            "Review the ATR evidence for " + ", ".join(missing) + "."
            if missing
            else "Evidence supports the listed factors. Record the authorized ATR conclusion separately."
        ),
        cites=CITES,
        missing_facts=policy_hold,
    )

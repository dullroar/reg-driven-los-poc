from datetime import date
from decimal import Decimal

import pytest

from los.calc.dti import calculate, maximum_qm_rate
from los.rules.ar22_ability_to_repay import asset_test, points_and_fees, portfolio_transfer, qm_presumption


@pytest.mark.spec("AT-81", "AT-82", "AT-92")
def test_atr_reference_payments_and_monthly_obligations():
    data = {
        "loan": {
            "type": "amortizing",
            "principal": "180000",
            "term_months": 360,
            "introductory_rate": "0.065",
            "fully_indexed_rate": "0.065",
            "source": "note",
            "verification": "verified",
        },
        "income": [
            {"description": "wages", "amount": "6000", "months": 1, "source": "payroll", "verification": "verified"}
        ],
        "debts": [
            {"description": name, "amount": amount, "months": months, "source": "review", "verification": "verified"}
            for name, amount, months in (
                ("property tax", "2400", 12),
                ("required insurance", "1200", 12),
                ("car loan", "350", 1),
                ("student loan", "150", 1),
            )
        ],
        "income_complete": True,
        "debt_complete": True,
    }
    result = calculate(data)
    assert result["covered_payment"] == Decimal("1137.72")
    assert result["monthly_debt"] == Decimal("1937.72")
    assert result["dti_percent"] == Decimal("32.30")
    assert result["residual_income"] == Decimal("4062.28")
    data["loan"]["principal"] = "200000"
    data["loan"]["introductory_rate"] = "0.07"
    data["loan"]["fully_indexed_rate"] = "0.07"
    assert calculate(data)["covered_payment"] == Decimal("1330.60")
    data["loan"]["introductory_rate"] = "0.06"
    data["loan"]["fully_indexed_rate"] = "0.075"
    assert round(calculate(data)["covered_payment"]) == 1398
    data["income"][0].update(description="crop income", amount="84000", months=12)
    data["debts"][0].update(description="association assessment", amount="1200", months=12)
    data["debts"][1].update(description="required flood premium", amount="3600", months=36)
    seasonal = calculate(data)
    assert seasonal["monthly_income"] == Decimal("7000.00")
    assert [item["monthly_amount"] for item in seasonal["debt_components"][:2]] == [Decimal("100.00")] * 2
    assert maximum_qm_rate([1, 36, 48, 60, 72], ["5", "7", "9", "9", "9"]) == Decimal("0.09")
    assert maximum_qm_rate([1, 60, 72], ["6", "8", "10"]) == Decimal("0.08")


@pytest.mark.spec("AR-22", "AT-83", "AT-84")
def test_atr_points_and_fees_tiers():
    first = points_and_fees(2026, "137958", "135000", "4100")
    second = points_and_fees(2026, "137957", "135000", "4100")
    assert first["limit"] == Decimal("4050") and first["passes"] is False
    assert second["limit"] == Decimal("4139") and second["passes"] is True
    assert points_and_fees(2027, "140000", "135000", "4296")["limit"] == Decimal("4296")


@pytest.mark.spec("AT-86")
def test_atr_asset_lookback():
    assets = {2024: "2600000000", 2025: "2900000000"}
    assert asset_test(date(2026, 3, 15), date(2026, 6, 1), assets) is True
    assert asset_test(date(2026, 4, 1), date(2026, 6, 1), assets) is False
    assert asset_test(date(2027, 3, 1), date(2027, 6, 1), {2025: "2700000000"}) is True
    assert asset_test(date(2027, 4, 1), date(2027, 6, 1), {}) is None


@pytest.mark.spec("AT-85")
def test_atr_presumption_and_transfer():
    assert qm_presumption("9.99", "6.50") == "safe_harbor"
    assert qm_presumption("10.00", "6.50") == "rebuttable_presumption"
    assert portfolio_transfer(date(2026, 1, 1), date(2026, 7, 1), small_creditor=True) is True
    assert portfolio_transfer(date(2026, 1, 1), date(2026, 7, 1), small_creditor=False) is False
    assert portfolio_transfer(date(2026, 1, 1), date(2029, 1, 1), small_creditor=False) is True


def test_atr_scope_consumer_dwelling_and_known_non_dwelling():
    from los.rules.ar22_ability_to_repay import assess_coverage
    from los.rules.base import RuleContext

    def scope(kind, purpose="consumer"):
        return assess_coverage(
            RuleContext.for_test(
                facts={("collateral", "C"): {"collateral_type": kind}},
                children={("credit_request", "R", "collateral_link"): ["L"]},
                parents={("collateral_link", "L", "collateral"): "C"},
                outcomes={("AR-01", "R"): purpose},
            ),
            "R",
        ).details["scope"]

    assert scope("dwelling_1_4") == "covered"
    assert scope("equipment") == "not_applicable"
    assert scope("farm_real_estate") == "unresolved"
    assert scope("dwelling_1_4", "business_commercial") == "not_applicable"


@pytest.mark.spec("AT-84", "AT-87", "AT-88", "AT-93")
def test_atr_qm_product_count_and_underwriting_payment():
    from los.rules.ar22_ability_to_repay import _qm
    from los.rules.base import RuleContext

    params = dict(
        zip(
            (f"qm_points_fees_tier_{name}" for name in ("a_min", "b_min", "c_min", "d_min", "b_limit", "d_limit")),
            map(Decimal, ("137958", "82775", "27592", "17245", "4139", "1380")),
            strict=True,
        )
    )
    params.update(
        qm_points_fees_tier_a_pct=Decimal("3"),
        qm_points_fees_tier_c_pct=Decimal("5"),
        qm_points_fees_tier_e_pct=Decimal("8"),
        qm_small_creditor_asset_threshold=Decimal("2785000000"),
        qm_small_creditor_transfer_count_max=2000,
        qm_portfolio_max_term_months=360,
        qm_portfolio_hpct_spread=Decimal("3.5"),
    )
    ctx = RuleContext.for_test(params=params)
    dti = {
        "loan": {
            "type": "amortizing",
            "principal": "200000",
            "term_months": 360,
            "introductory_rate": "0.05",
            "fully_indexed_rate": "0.075",
            "source": "terms",
            "verification": "verified",
        },
        "income": [
            {"description": "income", "amount": "6000", "months": 1, "source": "payroll", "verification": "verified"}
        ],
        "debts": [],
        "income_complete": True,
        "debt_complete": True,
    }
    qm = {
        "application_date": "2026-04-01",
        "consummation_date": "2026-06-01",
        "negative_amortization": False,
        "interest_only": False,
        "balloon": False,
        "substantially_equal": True,
        "forward_commitment": False,
        "term_months": 360,
        "note_amount": "200000",
        "total_loan_amount": "200000",
        "points_and_fees": "5000",
        "assets_by_year": {"2025": "2000000000"},
        "transferred_counts_by_year": {"2025": 2000},
        "five_year_max_rate": "0.09",
        "apr": "9.99",
        "apor": "6.50",
    }
    status, presumption, result = _qm(ctx, qm, dti)
    assert status == "qualified"
    assert presumption == "safe_harbor"
    assert result["covered_payment"] == Decimal("1609.25")
    assert result["covered_payment"] != Decimal("1398.43")
    for key, bad in (
        ("balloon", True),
        ("interest_only", True),
        ("negative_amortization", True),
        ("substantially_equal", False),
        ("term_months", 372),
    ):
        assert _qm(ctx, {**qm, key: bad}, dti)[0] == "non_qm"
    assert _qm(ctx, {**qm, "transferred_counts_by_year": {"2025": 2001}}, dti)[0] == "non_qm"
    assert _qm(ctx, {**qm, "forward_commitment": True, "acquirer_small_creditor": False}, dti)[0] == "non_qm"
    assert _qm(ctx, {**qm, "consummation_date": "2027-01-01"}, dti)[0] == "unresolved"


def test_atr_transfer_exceptions_and_asset_strict_boundary():
    close = date(2026, 1, 1)
    early = date(2026, 7, 1)
    assert portfolio_transfer(close, early, regulatory_action=True)
    assert portfolio_transfer(close, early, merger=True)
    assert asset_test(date(2026, 4, 1), close, {2025: "2785000000"}) is False
    assert asset_test(date(2027, 3, 31), date(2027, 6, 1), {2025: "2784999999"}) is True
    assert asset_test(date(2027, 4, 1), date(2027, 6, 1), {2025: "1"}) is None


def test_atr_points_and_fees_all_tier_boundaries():
    for year, bounds, expected in (
        (2026, (137958, 82775, 27592, 17245), ("4139", "1380")),
        (2027, (143215, 85929, 28643, 17902), ("4296", "1432")),
    ):
        a, b, c, d = bounds
        for principal, tier in (
            (a, "A"),
            (a - 1, "B"),
            (b, "B"),
            (b - 1, "C"),
            (c, "C"),
            (c - 1, "D"),
            (d, "D"),
            (d - 1, "E"),
        ):
            assert points_and_fees(year, principal, "10000", "0")["tier"] == tier
        assert points_and_fees(year, b, "10000", expected[0])["passes"]
        assert points_and_fees(year, d, "10000", expected[1])["passes"]


@pytest.mark.spec("AT-94")
def test_atr_documented_scope_exemption_and_permanent_phase(monkeypatch):
    from los.rules import atr_evidence_scope
    from los.rules.ar22_ability_to_repay import assess_coverage
    from los.rules.base import RuleContext

    def assessment(exclusion, valid, purpose="consumer", evidence_note="Fictional scope review", **request):
        monkeypatch.setattr(atr_evidence_scope, "current_scope", lambda *_: valid)
        return assess_coverage(
            RuleContext.for_test(
                facts={
                    ("collateral", "C"): {"collateral_type": "dwelling_1_4"},
                    ("credit_request", "R"): {
                        "atr_scope_evidence": {"exclusion": exclusion, "rationale": evidence_note},
                        **request,
                    },
                },
                children={("credit_request", "R", "collateral_link"): ["L"]},
                parents={("collateral_link", "L", "collateral"): "C"},
                outcomes={("AR-01", "R"): purpose},
            ),
            "R",
        ).details["scope"]

    assert assessment("timeshare", True) == "not_applicable"
    assert assessment("timeshare", False) == "unresolved"
    assert (
        assessment("construction_permanent_phase", True, initial_construction_of_dwelling=True, term_months=12)
        == "covered"
    )
    assert (
        assessment(
            "none",
            True,
            initial_construction_of_dwelling=True,
            term_months=12,
            evidence_note="Initial 12-month construction phase, renewable for another 12 months.",
        )
        == "not_applicable"
    )
    assert assessment("none", True, initial_construction_of_dwelling=True, term_months=13) == "covered"
    assert assessment("none", True, purpose="business_commercial") == "not_applicable"
    assert assessment("unknown", True) == "unresolved"


@pytest.mark.spec("AT-88", "AT-93")
@pytest.mark.parametrize("non_qm_reason", ["balloon", "term", "interest_only", "forward_commitment"])
def test_atr_general_evidence_stays_separate_from_non_qm(monkeypatch, non_qm_reason):
    from los.rules import atr_evidence_scope
    from los.rules.ar22_ability_to_repay import ability_to_repay
    from los.rules.base import RuleContext

    monkeypatch.setattr(atr_evidence_scope, "current", lambda *_: True)
    evidence = {
        "dti": {
            "loan": {
                "type": "amortizing",
                "principal": "180000",
                "term_months": 372 if non_qm_reason == "term" else 360,
                "introductory_rate": "0.065",
                "fully_indexed_rate": "0.065",
                "source": "note",
                "verification": "verified",
            },
            "income": [
                {"description": "wages", "amount": "6000", "months": 1, "source": "payroll", "verification": "verified"}
            ],
            "debts": [],
            "income_complete": True,
            "debt_complete": True,
        },
        "factors": {
            "employment": "verified",
            "simultaneous_loan": "not_applicable",
            "mortgage_obligations": "verified",
            "credit_history": "verified",
        },
        "qm": {
            "application_date": "2026-04-01",
            "consummation_date": "2026-06-01",
            "negative_amortization": False,
            "interest_only": non_qm_reason == "interest_only",
            "balloon": non_qm_reason == "balloon",
            "substantially_equal": True,
            "forward_commitment": non_qm_reason == "forward_commitment",
            "acquirer_small_creditor": False,
            "term_months": 372 if non_qm_reason == "term" else 360,
        },
    }

    def assess():
        ctx = RuleContext.for_test(
            params={"qm_portfolio_max_term_months": 360},
            facts={
                ("collateral", "C"): {"collateral_type": "dwelling_1_4"},
                ("credit_request", "R"): {"atr_evidence": evidence},
            },
            children={("credit_request", "R", "collateral_link"): ["L"]},
            parents={("collateral_link", "L", "collateral"): "C"},
            outcomes={("AR-01", "R"): "consumer"},
        )
        return ability_to_repay(ctx, "R")

    result = assess()
    assert result.outcome == "non_qm"
    assert result.details["general_atr_complete"] is True
    evidence["dti"]["income"][0]["verification"] = "unverified"
    result = assess()
    assert result.outcome == "indeterminate"
    assert result.details["general_atr_complete"] is False
    assert result.details["qm_status"] == "non_qm"


def test_atr_unsecured_without_purpose_is_outside_scope():
    from los.rules.ar22_ability_to_repay import assess_coverage
    from los.rules.base import RuleContext

    result = assess_coverage(RuleContext.for_test(), "R")
    assert result.outcome == "not_applicable"
    assert result.details["scope"] == "not_applicable"


def test_atr_no_structure_and_conflicting_dwelling_evidence():
    from los.rules.ar22_ability_to_repay import assess_coverage
    from los.rules.base import RuleContext

    def assess(kind, has_structure, structure=False):
        facts = {("collateral", "C"): {"collateral_type": kind, "has_structure": has_structure}}
        children = {("credit_request", "R", "collateral_link"): ["L"]}
        if structure:
            children[("collateral", "C", "structure")] = ["S"]
            facts[("structure", "S")] = {"structure_kind": "building", "residential_use": "Y", "residential_units": 1}
        ctx = RuleContext.for_test(
            facts=facts,
            children=children,
            parents={("collateral_link", "L", "collateral"): "C"},
            outcomes={("AR-01", "R"): "consumer"},
        )
        return assess_coverage(ctx, "R").details["scope"]

    assert assess("farm_real_estate", "N") == "not_applicable"
    assert assess("farm_real_estate", None) == "unresolved"
    assert assess("dwelling_1_4", "N") == "unresolved"
    assert assess("farm_real_estate", "N", structure=True) == "unresolved"

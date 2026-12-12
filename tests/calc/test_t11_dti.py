from decimal import Decimal

import pytest

from los.calc.dti import calculate


def evidence():
    return {
        "loan": {
            "type": "amortizing",
            "principal": "200000",
            "term_months": 360,
            "introductory_rate": "0.06",
            "fully_indexed_rate": "0.075",
            "source": "terms",
            "verification": "verified",
        },
        "income": [
            {"description": "wages", "amount": "6000", "months": 1, "source": "payroll", "verification": "verified"}
        ],
        "debts": [
            {
                "description": "other",
                "amount": "701.57",
                "months": 1,
                "source": "application",
                "verification": "application_disclosed",
            }
        ],
        "income_complete": True,
        "debt_complete": True,
    }


@pytest.mark.spec("038")
def test_dti_general_atr_and_residual():
    result = calculate(evidence())
    assert result["covered_payment"] == Decimal("1398.43")
    assert result["monthly_debt"] == Decimal("2100.00")
    assert result["dti_percent"] == Decimal("35.00")
    assert result["residual_income"] == Decimal("3900.00")


def test_dti_unverified_income_and_unresolved_debt():
    data = evidence()
    data["income"].append(
        {"description": "unverified", "amount": "500", "months": 1, "source": "claim", "verification": "unverified"}
    )
    data["debts"][0]["verification"] = "unverified"
    result = calculate(data)
    assert result["status"] == "incomplete"
    assert result["dti_percent"] is None
    assert result["monthly_income"] == Decimal("6000.00")
    assert result["exclusions"]


def test_dti_interest_only_recast_and_balloon():
    data = evidence()
    data["loan"].update(type="interest_only", remaining_months=300)
    assert calculate(data)["covered_payment"] == Decimal("1477.98")
    data["loan"].update(
        type="balloon", scheduled_max_payment="15000", higher_priced=True, schedule_basis="full_schedule"
    )
    assert calculate(data)["covered_payment"] == Decimal("15000.00")

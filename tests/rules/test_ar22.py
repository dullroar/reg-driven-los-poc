from datetime import date
from decimal import Decimal

import pytest

from los.rules.ar22_ability_to_repay import asset_test, points_and_fees, portfolio_transfer, qm_presumption


@pytest.mark.spec('AR-22')
def test_atr_points_and_fees_tiers():
    assert points_and_fees(2026, '137958', '135000', '4100')['passes'] is False
    assert points_and_fees(2026, '137957', '135000', '4100')['passes'] is True
    assert points_and_fees(2027, '140000', '135000', '4296')['limit'] == Decimal('4296')


def test_atr_asset_lookback():
    assets = {2024: '2600000000', 2025: '2900000000'}
    assert asset_test(date(2026, 3, 15), date(2026, 6, 1), assets) is True
    assert asset_test(date(2026, 4, 1), date(2026, 6, 1), assets) is False
    assert asset_test(date(2027, 3, 1), date(2027, 6, 1), {2025: '2700000000'}) is True
    assert asset_test(date(2027, 4, 1), date(2027, 6, 1), {}) is None


def test_atr_presumption_and_transfer():
    assert qm_presumption('9.99', '6.50') == 'safe_harbor'
    assert qm_presumption('10.00', '6.50') == 'rebuttable_presumption'
    assert portfolio_transfer(date(2026, 1, 1), date(2026, 7, 1), small_creditor=True) is True
    assert portfolio_transfer(date(2026, 1, 1), date(2026, 7, 1), small_creditor=False) is False
    assert portfolio_transfer(date(2026, 1, 1), date(2029, 1, 1), small_creditor=False) is True


def test_atr_scope_consumer_dwelling_and_known_non_dwelling():
    from los.rules.ar22_ability_to_repay import assess_coverage
    from los.rules.base import RuleContext

    def scope(kind, purpose='consumer'):
        return assess_coverage(RuleContext.for_test(
            facts={('collateral', 'C'): {'collateral_type': kind}},
            children={('credit_request', 'R', 'collateral_link'): ['L']},
            parents={('collateral_link', 'L', 'collateral'): 'C'},
            outcomes={('AR-01', 'R'): purpose},
        ), 'R').details['scope']

    assert scope('dwelling_1_4') == 'covered'
    assert scope('equipment') == 'not_applicable'
    assert scope('farm_real_estate') == 'unresolved'
    assert scope('dwelling_1_4', 'business_commercial') == 'not_applicable'

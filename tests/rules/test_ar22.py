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

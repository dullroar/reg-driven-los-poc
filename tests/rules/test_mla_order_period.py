from datetime import datetime

from los.rules.mla_order_period import longer_than_thirty_days


def test_mla_fall_back_thirty_civil_day_order_is_not_longer():
    start = datetime.fromisoformat("2026-10-05T00:00:00-05:00")
    end = datetime.fromisoformat("2026-11-04T00:00:00-06:00")
    assert not longer_than_thirty_days(start, end)
    assert longer_than_thirty_days(start, datetime.fromisoformat("2026-11-05T00:00:00-06:00"))

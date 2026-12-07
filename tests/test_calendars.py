from datetime import date
from pathlib import Path

import pytest

from los.calendars import (
    BD_G,
    BD_P,
    CD,
    DEADLINE,
    FCA_PART_617_CALENDAR,
    WAITING,
    Calendars,
    add_days,
    fca_part_617_calendar,
    is_business_day,
    nth_day_before,
    presumed_receipt,
    reg_b_business_days,
    stricter,
)

REFERENCE = Path(__file__).resolve().parent.parent / "data" / "reference"


@pytest.fixture(scope="module")
def cal() -> Calendars:
    return Calendars.from_reference(REFERENCE)


@pytest.mark.spec("CAL-1")
def test_at01_dates(cal):
    # Sixth element received Mon 2027-03-01: due Thu 2027-03-04 (3 business days).
    assert add_days(date(2027, 3, 1), 3, BD_G, cal) == date(2027, 3, 4)
    assert add_days(date(2027, 3, 1), 3, BD_P, cal) == date(2027, 3, 4)


@pytest.mark.spec("CAL-1", "CAL-2")
def test_at02_dates(cal):
    receipt = presumed_receipt(date(2027, 3, 4), cal)
    assert receipt == date(2027, 3, 8)  # Fri, Sat, Mon
    assert add_days(receipt, 4, BD_P, cal) == date(2027, 3, 12)
    assert nth_day_before(date(2027, 3, 12), 4, BD_P, cal) == date(2027, 3, 8)


@pytest.mark.spec("CAL-1", "CAL-2")
def test_at03_dates(cal):
    assert add_days(date(2027, 3, 9), 3, BD_P, cal) == date(2027, 3, 12)
    receipt = presumed_receipt(date(2027, 3, 9), cal)
    assert receipt == date(2027, 3, 12)
    assert add_days(receipt, 3, BD_P, cal) == date(2027, 3, 16)


@pytest.mark.spec("CAL-1")
def test_at04_dates(cal):
    assert add_days(date(2027, 3, 11), 3, BD_P, cal) == date(2027, 3, 15)


@pytest.mark.spec("CAL-1")
def test_at05_calendar_days(cal):
    assert add_days(date(2027, 3, 1), 30, CD, cal) == date(2027, 3, 31)


@pytest.mark.spec("CAL-1")
def test_zero_count_and_start_day_not_counted(cal):
    assert add_days(date(2027, 3, 1), 0, CD, cal) == date(2027, 3, 1)
    assert add_days(date(2027, 3, 1), 1, CD, cal) == date(2027, 3, 2)
    with pytest.raises(ValueError):
        add_days(date(2027, 3, 1), -1, CD, cal)


@pytest.mark.spec("CAL-1")
def test_holiday_in_window(cal):
    # Thu 2027-11-25 is Thanksgiving. 2 days after Wed 11-24 skips it.
    assert add_days(date(2027, 11, 24), 2, BD_P, cal) == date(2027, 11, 27)  # Fri 26, Sat 27
    assert add_days(date(2027, 11, 24), 2, BD_G, cal) == date(2027, 11, 29)  # Fri 26, Mon 29


@pytest.mark.spec("CAL-1")
def test_saturday_counts_in_bd_p_only(cal):
    friday = date(2027, 3, 5)
    assert add_days(friday, 1, BD_P, cal) == date(2027, 3, 6)
    assert add_days(friday, 1, BD_G, cal) == date(2027, 3, 8)
    assert not is_business_day(date(2027, 3, 7), BD_P, cal)  # Sunday


@pytest.mark.spec("CAL-1")
def test_year_end(cal):
    # Fri 2027-12-24 is the observed Christmas holiday. Mon 12-27 is a business day.
    assert add_days(date(2027, 12, 23), 1, BD_G, cal) == date(2027, 12, 27)
    assert add_days(date(2027, 12, 30), 2, BD_G, cal) == date(2028, 1, 4)  # Fri 12-31 observed, Mon 01-03, Tue 01-04


@pytest.mark.spec("CAL-1")
def test_christmas_2027_observed_friday(cal):
    friday, saturday = date(2027, 12, 24), date(2027, 12, 25)
    assert is_business_day(friday, BD_P, cal)
    assert not is_business_day(friday, BD_G, cal)
    assert not is_business_day(saturday, BD_P, cal)
    assert not is_business_day(saturday, BD_G, cal)
    assert is_business_day(friday, CD, cal)


@pytest.mark.spec("CAL-1")
def test_office_closed_blocks_bd_g_only():
    cal = Calendars(holidays={}, office_closed=frozenset({date(2027, 3, 3)}))
    assert not is_business_day(date(2027, 3, 3), BD_G, cal)
    assert is_business_day(date(2027, 3, 3), BD_P, cal)
    with pytest.raises(ValueError):
        is_business_day(date(2027, 3, 3), "XX", cal)


@pytest.mark.spec("CAL-3")
def test_stricter():
    early, late = date(2027, 3, 1), date(2027, 3, 5)
    assert stricter(early, late, DEADLINE) == early
    assert stricter(late, early, WAITING) == late
    with pytest.raises(ValueError):
        stricter(early, late, "other")


@pytest.mark.spec("CAL-3")
def test_reg_b_business_days(cal):
    friday = date(2027, 3, 5)
    assert reg_b_business_days(friday, 3, DEADLINE, cal) == date(2027, 3, 9)  # BD-P: Sat, Mon, Tue
    assert reg_b_business_days(friday, 3, WAITING, cal) == date(2027, 3, 10)  # BD-G: Mon, Tue, Wed


@pytest.mark.spec("CAL-4")
def test_fca_part_617_is_calendar_days():
    assert FCA_PART_617_CALENDAR == CD
    assert fca_part_617_calendar() == CD

"""Tests of the clock."""

from datetime import UTC, date, datetime, timedelta, timezone

import pytest

from los.clock import INSTITUTION_ZONE, FixedClock, SystemClock, default_clock

START = datetime(2027, 3, 1, 9, 30, tzinfo=timezone(timedelta(hours=-6)))


def test_fixed_clock_holds_and_advances():
    clock = FixedClock(START)
    assert clock.now() == START
    assert clock.today() == date(2027, 3, 1)
    clock.advance(days=1, hours=2)
    assert clock.now() == START + timedelta(days=1, hours=2)
    clock.set(START)
    assert clock.now() == START


def test_fixed_clock_needs_an_offset():
    with pytest.raises(ValueError):
        FixedClock(datetime(2027, 3, 1))
    with pytest.raises(ValueError):
        FixedClock(START).set(datetime(2027, 3, 1))


def test_today_uses_the_institution_zone():
    late = datetime(2027, 3, 2, 3, 0, tzinfo=UTC)  # 21:00 on 1 March in Chicago
    assert FixedClock(late).today() == date(2027, 3, 1)


def test_system_clock_has_an_offset():
    clock = SystemClock(INSTITUTION_ZONE)
    assert clock.now().utcoffset() is not None
    assert isinstance(clock.today(), date)


def test_default_clock_reads_los_now(monkeypatch):
    monkeypatch.setenv("LOS_NOW", "2027-03-01T09:30:00-06:00")
    clock = default_clock()
    assert isinstance(clock, FixedClock)
    assert clock.now() == START


def test_default_clock_without_los_now_is_the_system_clock(monkeypatch):
    monkeypatch.delenv("LOS_NOW", raising=False)
    assert isinstance(default_clock(), SystemClock)

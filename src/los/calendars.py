"""The three calendars and the day counting rules (specification section 7.1).

- `CD`: calendar days. Every day counts.
- `BD-G`: general business days. Not Saturday, not Sunday, not an observed holiday, not an office closure.
- `BD-P`: precise business days. Every day except Sunday and the legal holidays themselves.

The module reads no clock and no database. The caller gives the dates.
"""

import csv
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

from los.spec import implements

CD = "CD"
BD_G = "BD-G"
BD_P = "BD-P"
CALENDARS = (CD, BD_G, BD_P)

# CAL-4: FCA Part 617 periods are stated in "days". Count them as calendar days.
FCA_PART_617_CALENDAR = "CD"  # CAL-4


@implements("CAL-4")
def fca_part_617_calendar() -> str:
    """The calendar for FCA Part 617 periods (CAL-4)."""
    return FCA_PART_617_CALENDAR


DEADLINE = "deadline"  # a period that must end by a date: the stricter result is the earlier date
WAITING = "waiting"  # a period that must pass before an act: the stricter result is the later date


@dataclass(frozen=True)
class Calendars:
    """Holiday data for the calendars.

    `holidays` holds the legal holiday dates (column `date`) with the day on which the office is closed
    (column `observed_date`). `office_closed` holds the other closure dates.
    """

    holidays: dict[date, date] = field(default_factory=dict)
    office_closed: frozenset[date] = frozenset()
    closure_reader: object = field(default=None, repr=False, compare=False)

    @classmethod
    def from_reference(cls, reference_dir: str | Path, *, conn=None, as_of=None) -> "Calendars":
        base = Path(reference_dir)
        holidays: dict[date, date] = {}
        with (base / "holidays.csv").open(newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                legal = date.fromisoformat(row["date"])
                observed = (row.get("observed_date") or "").strip()
                holidays[legal] = date.fromisoformat(observed) if observed else legal
        closed: set[date] = set()
        with (base / "office_closed.csv").open(newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                closed.add(date.fromisoformat(row["date"]))
        native_closed = frozenset(closed)
        reader = None
        if conn is not None and as_of is not None:

            def reader():
                from los.suite_data import read_los_setting

                if conn.execute("SELECT 1 FROM rdd_binding WHERE singleton=1").fetchone() is None:
                    return native_closed
                selected = read_los_setting(
                    conn,
                    "policy.native.office_closures",
                    as_of() if callable(as_of) else as_of,
                    unit="none",
                    selector="recorded_date",
                    value_type="table",
                )
                if selected is None or not isinstance(selected.value, list):
                    raise ValueError("The dated office closures are unavailable.")
                try:
                    dates = {date.fromisoformat(row["date"]) for row in selected.value}
                    if len(dates) != len(selected.value):
                        raise ValueError("duplicate closure")
                except (TypeError, ValueError, KeyError):
                    raise ValueError("The dated office closures are malformed.") from None
                return frozenset(dates)

            reader()
        return cls(holidays=holidays, office_closed=native_closed, closure_reader=reader)

    def closed_dates(self):
        return self.closure_reader() if self.closure_reader is not None else self.office_closed

    @property
    def observed_days(self) -> frozenset[date]:
        return frozenset(self.holidays.values())


def is_business_day(day: date, calendar: str, calendars: Calendars) -> bool:
    """True when `day` counts in `calendar` (`CD`, `BD-G` or `BD-P`)."""
    if calendar == CD:
        return True
    if calendar == BD_G:
        return day.weekday() < 5 and day not in calendars.observed_days and day not in calendars.closed_dates()
    if calendar == BD_P:
        # Regulation Z comment 2(a)(6)-2: a Saturday counts; an observed-holiday Friday counts.
        return day.weekday() != 6 and day not in calendars.holidays
    raise ValueError(f"unknown calendar: {calendar}")


@implements("CAL-1")
def add_days(start: date, count: int, calendar: str, calendars: Calendars) -> date:
    """Move forward `count` days of `calendar`. Counting starts the day after `start`."""
    if count < 0:
        raise ValueError("count must not be negative")
    day = start
    left = count
    while left > 0:
        day += timedelta(days=1)
        if is_business_day(day, calendar, calendars):
            left -= 1
    return day


@implements("CAL-1")
def nth_day_before(end: date, count: int, calendar: str, calendars: Calendars) -> date:
    """Move back `count` days of `calendar`. Counting starts the day before `end`."""
    if count < 0:
        raise ValueError("count must not be negative")
    day = end
    left = count
    while left > 0:
        day -= timedelta(days=1)
        if is_business_day(day, calendar, calendars):
            left -= 1
    return day


@implements("CAL-2")
def presumed_receipt(sent: date, calendars: Calendars) -> date:
    """A disclosure not given in person is presumed received 3 BD-P after delivery or mailing."""
    return add_days(sent, 3, BD_P, calendars)


@implements("CAL-3")
def stricter(first: date, second: date, direction: str) -> date:
    """The more restrictive of two dates: the earlier for a deadline, the later for a waiting period."""
    if direction == DEADLINE:
        return min(first, second)
    if direction == WAITING:
        return max(first, second)
    raise ValueError(f"unknown direction: {direction}")


@implements("CAL-3")
def reg_b_business_days(start: date, count: int, direction: str, calendars: Calendars) -> date:
    """Count Regulation B business days both ways (BD-G and BD-P) and return the stricter date.

    It reads no parameter. Decision OI-04 can later replace it.
    """
    general = add_days(start, count, BD_G, calendars)
    precise = add_days(start, count, BD_P, calendars)
    return stricter(general, precise, direction)

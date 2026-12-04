"""The clock. All business time comes from here, so a test or a demonstration can set it.

The institution time zone is `INSTITUTION_ZONE`. Business days and deadlines use that zone.
"""

import os
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

INSTITUTION_ZONE = "America/Chicago"


class Clock:
    """The contract of a clock."""

    def now(self) -> datetime:
        """Return the current moment, with a UTC offset."""
        raise NotImplementedError

    def today(self) -> date:
        """Return the current date in the institution time zone."""
        return self.now().astimezone(ZoneInfo(INSTITUTION_ZONE)).date()


class SystemClock(Clock):
    """Reads the system time in the institution time zone."""

    def __init__(self, zone: str = INSTITUTION_ZONE) -> None:
        self.zone = ZoneInfo(zone)

    def now(self) -> datetime:
        """Return the system time, with the offset of the zone."""
        return datetime.now(self.zone)

    def today(self) -> date:
        """Return the date in the zone of this clock."""
        return self.now().date()


class FixedClock(Clock):
    """A clock that holds one moment until a test or a demonstration changes it."""

    def __init__(self, start: datetime) -> None:
        self._moment = self._checked(start)

    @staticmethod
    def _checked(moment: datetime) -> datetime:
        if moment.tzinfo is None or moment.utcoffset() is None:
            raise ValueError("a clock moment needs a UTC offset")
        return moment

    def now(self) -> datetime:
        """Return the held moment."""
        return self._moment

    def set(self, moment: datetime) -> None:
        """Set the held moment. It must have a UTC offset."""
        self._moment = self._checked(moment)

    def advance(self, days: int = 0, hours: int = 0) -> None:
        """Move the held moment forward by days and hours."""
        self._moment = self._moment + timedelta(days=days, hours=hours)


def default_clock() -> Clock:
    """Return a `FixedClock` if the environment variable `LOS_NOW` holds a timestamp, else a `SystemClock`."""
    text = os.environ.get("LOS_NOW", "").strip()
    if text:
        return FixedClock(datetime.fromisoformat(text))
    return SystemClock()

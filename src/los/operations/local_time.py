"""Convert screen times using the institution clock's zone contract."""

from datetime import UTC, date, datetime, time
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE

ZONE = ZoneInfo(INSTITUTION_ZONE)


def local_instant(value: object) -> datetime | None:
    """Convert an offset-bearing instant. Do not guess a zone for a naive time."""
    try:
        parsed = value if isinstance(value, datetime) else datetime.fromisoformat(str(value))
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            return None
        return parsed.astimezone(ZONE)
    except (ValueError, TypeError):
        return None


def local_date(value: object) -> str | None:
    """Keep a calendar date unchanged; convert an instant before taking its date."""
    if isinstance(value, date) and not isinstance(value, datetime):
        return value.isoformat()
    text = str(value)
    if len(text) == 10:
        try:
            return date.fromisoformat(text).isoformat()
        except ValueError:
            return None
    parsed = local_instant(value)
    return parsed.date().isoformat() if parsed else None


def local_display(value: object) -> str | None:
    """Show the zone and offset so the repeated hour has two distinct labels."""
    text = str(value)
    if len(text) == 10:
        return local_date(value)
    parsed = local_instant(value)
    if parsed is None:
        return None
    offset = parsed.strftime("%z")
    return f"{parsed:%Y-%m-%d %H:%M} {parsed.tzname()} (UTC{offset[:3]}:{offset[3:]})"


def local_field(value: object) -> str | None:
    """Keep an explicit offset on a timestamp displayed in an editable field."""
    parsed = local_instant(value)
    return parsed.isoformat() if parsed else None


def wall_instant(day: str, hour: str, fold: str = "") -> datetime:
    """Convert an entered local wall time; require a choice for a repeated hour."""
    local = datetime.combine(date.fromisoformat(day), time.fromisoformat(hour))
    if local.tzinfo is not None:
        raise ValueError("Enter a local time without an offset.")
    choices = []
    for choice in (0, 1):
        candidate = local.replace(tzinfo=ZONE, fold=choice)
        if candidate.astimezone(UTC).astimezone(ZONE).replace(tzinfo=None) == local:
            choices.append(candidate)
    if not choices:
        raise ValueError("This local time does not exist. Choose another time.")
    if len({item.utcoffset() for item in choices}) > 1:
        if fold not in ("0", "1"):
            raise ValueError("This local time occurs twice. Choose the first or second occurrence.")
        return choices[int(fold)]
    return choices[0]

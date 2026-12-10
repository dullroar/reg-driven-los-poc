"""Scratch HELOC timing interpretation; inputs require independent document validation."""

from dataclasses import dataclass
from datetime import date, datetime

from los.deadlines.respa_counseling import instant
from los.rules.respa_transaction import iso_date


@dataclass(frozen=True)
class Timing:
    kind: str
    anchor: datetime | None = None
    due: date | None = None


def timing(data, open_dates, now):
    """Inspect an already validated attestation; never pass untrusted client input."""
    if data.get("election") != "1026.40" or data.get("eligible") is not True:
        return Timing("review")
    now = instant(now)
    if now is None:
        return Timing("review")
    channel = data.get("channel")
    if channel in ("direct", "electronic", "mailed_to_consumer"):
        anchor = instant(data.get("application_provided_at"))
        if anchor is None or anchor > now:
            return Timing("review")
        return Timing("direct", anchor, anchor.date())
    if channel not in ("telephone", "intermediary", "publication"):
        return Timing("review")
    anchor = instant(data.get("application_received_at"))
    through = iso_date(data.get("calendar_through"))
    if anchor is None or anchor > now or through is None or not isinstance(open_dates, list):
        return Timing("review")
    dates = [iso_date(d) for d in open_dates]
    if any(d is None or not anchor.date() < d <= through for d in dates) or len(set(dates)) != len(dates):
        return Timing("review")
    days = sorted(dates)
    return Timing("delayed", anchor, days[2]) if len(days) >= 3 else Timing("review")


def timely(result, provided_at):
    """Compare direct accompaniment to the instant; delayed delivery by local day."""
    provided = instant(provided_at)
    if provided is None or result.anchor is None or result.due is None:
        return None
    if result.kind == "direct":
        return provided <= result.anchor
    if result.kind == "delayed":
        return provided.date() <= result.due
    return None

"""Scratch N-18 evidence matcher; requires trusted immutable event records from caller.

This prototype is not a service, a legal-content verifier, or an external delivery.
"""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Finding:
    status: str
    event_id: str | None = None
    due_at: datetime | None = None


def _instant(value):
    return isinstance(value, datetime) and value.tzinfo is not None and value.utcoffset() is not None


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def assess(referral, deliveries):
    if not isinstance(referral, dict) or not isinstance(deliveries, list):
        return Finding("review")
    if referral.get("covered") == "exempt" or referral.get("affiliated") is False:
        return Finding("not_applicable")
    ids = ("application_id", "request_id", "referral_id", "recipient_id", "provider_id")
    if (
        referral.get("covered") != "covered"
        or referral.get("affiliated") is not True
        or not all(_text(referral.get(k)) for k in ids)
        or not _instant(referral.get("referred_at"))
        or type(referral.get("required_use")) is not bool
    ):
        return Finding("review")
    due = referral["referred_at"]
    if referral["required_use"] and referral.get("referrer") != "lender":
        return Finding("review")  # attorney-engagement and other required-use paths not modeled
    if referral["required_use"]:
        applied = referral.get("applied_at")
        if not _instant(applied):
            return Finding("review")
        due = min(due, applied)
    match, incomplete = [], False
    for item in deliveries:
        if not isinstance(item, dict) or any(item.get(k) != referral[k] for k in ids):
            continue
        if (
            item.get("template") != "N-18"
            or not all(_text(item.get(k)) for k in ("event_id", "communication_id", "content_hash"))
            or not _instant(item.get("delivered_at"))
            or item.get("separate_paper") is not True
            or item.get("relationship_disclosed") is not True
            or item.get("charge_estimate_disclosed") is not True
        ):
            incomplete = True
            continue
        match.append(item)
    if any(item["delivered_at"] <= due for item in match):
        first = min((item for item in match if item["delivered_at"] <= due), key=lambda x: x["delivered_at"])
        return Finding("met", first["event_id"], due)
    if incomplete:
        return Finding("review", due_at=due)
    # The lender/GFE timing alternative and interaction with required-use timing need
    # independently sourced case-specific legal and delivery evidence, not an LE shortcut.
    if referral.get("referrer") == "lender":
        return Finding("review", due_at=due)
    if match:
        return Finding("late", min(match, key=lambda x: x["delivered_at"])["event_id"], due)
    return Finding("open", due_at=due)

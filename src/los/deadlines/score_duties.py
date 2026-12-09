"""Persistent DL-30 duties for each request and consumer.

The PoC has no request-to-party association: each individual borrower on the
application is considered for each request. An assessment event marks changes,
including a period with no duties, so a later return opens a new occurrence.
"""

import hashlib
import json
from dataclasses import dataclass
from decimal import Decimal

from los.errors import ControlError
from los.rules.ar18_risk_based_pricing import BORROWER_ROLES
from los.rules.determinations import effective_outcome
from los.runtime import Runtime
from los.workflow.events import Event, events_of, record_event, register_event_type

OPENED = "score_duty_opened"
ASSESSED = "score_duties_assessed"
register_event_type(OPENED, "A risk-based pricing notice duty opened")
register_event_type(ASSESSED, "The current risk-based pricing duties were assessed")

_NOTICE = {"notice_required": "N-12", "score_disclosure_exception": "N-13"}
_PRICING = (
    "note_rate",
    "rate_type",
    "apr",
    "margin",
    "index_name",
    "externally_published_index",
    "first_adjust_date",
    "adjust_frequency",
    "periodic_cap",
    "lifetime_cap",
    "floor",
    "adjustment_factors",
    "accrual_basis",
    "used_credit_report_id",
    "used_credit_score_id",
    "materially_less_favorable_terms",
)
_COLLATERAL = ("collateral_type", "residential_units", "attached_to_real_property")
_running: set[tuple[int, str]] = set()


@dataclass(frozen=True)
class ScoreDuty:
    """A single persistent occurrence of a consumer notice duty."""

    trigger: Event
    request_id: str
    party_id: str
    notice_id: str
    fingerprint: str


def _value(rt: Runtime, entity: str, entity_id: str, attribute: str) -> object:
    fact = rt.store.get(entity, entity_id, attribute)
    return fact.value if fact else None


def _canonical(value: object) -> object:
    if isinstance(value, Decimal):
        return str(value.normalize())
    if isinstance(value, dict):
        return {key: _canonical(item) for key, item in sorted(value.items())}
    if isinstance(value, (list, tuple)):
        return [_canonical(item) for item in value]
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return value


def _digest(value: object) -> str:
    encoded = json.dumps(_canonical(value), sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(encoded.encode()).hexdigest()


def _fingerprint(rt: Runtime, request_id: str) -> str:
    rows = rt.conn.execute(
        "SELECT id FROM pricing_terms WHERE credit_request_id = ? ORDER BY id", (request_id,)
    ).fetchall()
    # Match AR-18's latest-date selection and stable tie break.
    terms = (
        max(rows, key=lambda row: (str(_value(rt, "pricing_terms", row["id"], "rate_set_date") or ""), row["id"]))
        if rows
        else None
    )
    pricing = {name: _value(rt, "pricing_terms", terms["id"], name) for name in _PRICING} if terms else {}
    links = rt.conn.execute(
        "SELECT collateral_id FROM collateral_link WHERE credit_request_id = ? ORDER BY collateral_id", (request_id,)
    ).fetchall()
    collateral = [
        {
            "id": row["collateral_id"],
            **{name: _value(rt, "collateral", row["collateral_id"], name) for name in _COLLATERAL},
        }
        for row in links
    ]
    score_id = pricing.get("used_credit_score_id")
    score = (
        {name: _value(rt, "credit_score", str(score_id), name) for name in ("score", "model_name", "model_version")}
        if score_id
        else {}
    )
    request = {
        name: _value(rt, "credit_request", request_id, name)
        for name in (
            "note_amount",
            "approved_amount",
            "term_months",
            "amortization_months",
            "payment_frequency",
            "credit_form",
        )
    }
    return _digest({"pricing": pricing, "score": score, "request": request, "collateral": collateral})


def _assessment(rt: Runtime, application_id: str) -> tuple[list[dict[str, str]], bool]:
    parties: set[str] = set()
    unknown_party = False
    links = rt.conn.execute(
        "SELECT id, party_id FROM application_party WHERE application_id = ? ORDER BY id", (application_id,)
    ).fetchall()
    for link in links:
        role = _value(rt, "application_party", link["id"], "role")
        if role is None:
            unknown_party = True
        elif role in BORROWER_ROLES:
            kind = _value(rt, "party", link["party_id"], "party_kind")
            if kind == "individual":
                parties.add(link["party_id"])
            elif kind is None:
                unknown_party = True
    requests = rt.conn.execute(
        "SELECT id FROM credit_request WHERE application_id = ? ORDER BY id", (application_id,)
    ).fetchall()
    unresolved = not requests
    duties: list[dict[str, str]] = []
    for request in requests:
        request_id = request["id"]
        outcome = effective_outcome(rt.conn, "AR-18", request_id)
        if outcome is None or outcome == "indeterminate":
            unresolved = True
        elif outcome in _NOTICE:
            unresolved |= unknown_party or not parties
            fingerprint = _fingerprint(rt, request_id)
            duties.extend(
                {
                    "request_id": request_id,
                    "party_id": party_id,
                    "notice_id": _NOTICE[outcome],
                    "fingerprint": fingerprint,
                }
                for party_id in sorted(parties)
            )
    return duties, unresolved


def assessment_unresolved(rt: Runtime, application_id: str) -> bool:
    """Return whether the current assessment lacks facts needed to close the aggregate."""
    return _assessment(rt, application_id)[1]


def _duty(event: Event) -> ScoreDuty:
    payload = event.payload
    return ScoreDuty(event, payload["request_id"], payload["party_id"], payload["notice_id"], payload["fingerprint"])


def registered_duties(rt: Runtime, application_id: str) -> list[ScoreDuty]:
    """Return all registered occurrences, including superseded occurrences."""
    return [_duty(event) for event in events_of(rt, application_id, OPENED)]


def register_duties(rt: Runtime, application_id: str) -> None:
    """Persist current duties once per uninterrupted assessment; safe to call repeatedly."""
    key = (id(rt.conn), application_id)
    if key in _running:
        return
    _running.add(key)
    try:
        duties, unresolved = _assessment(rt, application_id)
        signature = _digest({"duties": duties, "unresolved": unresolved})
        markers = events_of(rt, application_id, ASSESSED)
        marker = max(markers, key=lambda event: event.event_id) if markers else None
        if marker is None or marker.payload.get("signature") != signature:
            previous = _active_for_marker(rt, application_id, marker) if marker else []
            wanted = {_digest(duty) for duty in duties}
            retained = [d.trigger.event_id for d in previous if _digest(_identity(d)) in wanted]
            marker = record_event(
                rt,
                application_id,
                ASSESSED,
                by="score-duty-registry",
                payload={"signature": signature, "retained": retained},
            )
        existing = {
            (d.request_id, d.party_id, d.notice_id, d.fingerprint)
            for d in _active_for_marker(rt, application_id, marker)
        }
        for duty in duties:
            identity = (duty["request_id"], duty["party_id"], duty["notice_id"], duty["fingerprint"])
            if identity not in existing:
                record_event(
                    rt,
                    application_id,
                    OPENED,
                    by="score-duty-registry",
                    payload={**duty, "assessment_id": marker.event_id},
                )
    finally:
        _running.remove(key)


def _identity(duty: ScoreDuty) -> dict[str, str]:
    return {
        "request_id": duty.request_id,
        "party_id": duty.party_id,
        "notice_id": duty.notice_id,
        "fingerprint": duty.fingerprint,
    }


def _active_for_marker(rt: Runtime, application_id: str, marker: Event) -> list[ScoreDuty]:
    retained = set(marker.payload.get("retained", []))
    return [
        d
        for d in registered_duties(rt, application_id)
        if d.trigger.event_id in retained or d.trigger.payload.get("assessment_id") == marker.event_id
    ]


def active_duties(rt: Runtime, application_id: str) -> list[ScoreDuty]:
    """Return current registered duties; never create events on a read."""
    duties, unresolved = _assessment(rt, application_id)
    markers = events_of(rt, application_id, ASSESSED)
    if not markers:
        return []
    marker = max(markers, key=lambda event: event.event_id)
    if marker.payload.get("signature") != _digest({"duties": duties, "unresolved": unresolved}):
        return []
    return _active_for_marker(rt, application_id, marker)


def current_duty_id(rt: Runtime, application_id: str, credit_request_id: str, party_id: str, notice_id: str) -> int:
    """Return the exact current trigger or refuse to attach proof to another duty."""
    matches = [
        duty.trigger.event_id
        for duty in active_duties(rt, application_id)
        if (duty.request_id, duty.party_id, duty.notice_id) == (credit_request_id, party_id, notice_id)
    ]
    if len(matches) != 1:
        raise ControlError("No exact current score notice duty exists for this request, consumer and notice.")
    return matches[0]

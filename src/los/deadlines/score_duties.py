"""Persistent DL-30 duties for each request and consumer.

The PoC has no request-to-party association: each individual borrower on the
application is considered for each request. An assessment event marks changes,
including a period with no duties, so a later return opens a new occurrence.
"""

import hashlib
import json
from dataclasses import dataclass
from decimal import Decimal

from los.db.connection import transaction
from los.errors import ControlError
from los.rules.ar18_risk_based_pricing import BORROWER_ROLES
from los.rules.determinations import effective_outcome
from los.runtime import Runtime
from los.services.score_notice_basis import resolve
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
_REQUEST = (
    "requested_amount",
    "approved_amount",
    "term_months",
    "amortization_months",
    "payment_frequency",
    "credit_form",
)
_SCORE = ("score", "model_name", "model_version", "range_low", "range_high", "score_date", "key_factors")


@dataclass(frozen=True)
class ScoreDuty:
    """A single persistent occurrence of a consumer notice duty."""

    trigger: Event
    request_id: str
    party_id: str
    notice_id: str
    fingerprint: str
    route: str = "review"
    basis_id: int | None = None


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
        "SELECT id FROM pricing_terms WHERE credit_request_id = ? ORDER BY rowid", (request_id,)
    ).fetchall()
    # Match AR-18's latest-date selection and stable tie break.
    terms = (
        max(rows, key=lambda row: (str(_value(rt, "pricing_terms", row["id"], "rate_set_date") or ""), row["id"]))
        if rows
        else None
    )
    pricing = {name: _value(rt, "pricing_terms", terms["id"], name) for name in _PRICING} if terms else {}
    links = rt.conn.execute(
        "SELECT collateral_id FROM collateral_link WHERE credit_request_id = ? GROUP BY collateral_id"
        " ORDER BY MIN(rowid)",
        (request_id,),
    ).fetchall()
    collateral = [
        {
            "id": row["collateral_id"],
            **{name: _value(rt, "collateral", row["collateral_id"], name) for name in _COLLATERAL},
        }
        for row in links
    ]
    score_id = pricing.get("used_credit_score_id")
    score = {name: _value(rt, "credit_score", str(score_id), name) for name in _SCORE} if score_id else {}
    request = {name: _value(rt, "credit_request", request_id, name) for name in _REQUEST}
    approved = request.pop("approved_amount")
    proposed = request.pop("requested_amount")
    request["amount"] = approved if approved is not None else proposed
    return _digest({"pricing": pricing, "score": score, "request": request, "collateral": collateral})


def consumers_of(rt: Runtime, application_id: str) -> tuple[set[str], bool]:
    """Return known individual borrower parties and whether their membership is incomplete."""
    parties: set[str] = set()
    unknown_party = False
    links = rt.conn.execute(
        "SELECT id, party_id FROM application_party WHERE application_id = ? ORDER BY rowid", (application_id,)
    ).fetchall()
    for link in links:
        role = _value(rt, "application_party", link["id"], "role")
        if role in (None, "Unknown"):
            unknown_party = True
        elif role in BORROWER_ROLES:
            kind = _value(rt, "party", link["party_id"], "party_kind")
            if kind == "individual":
                parties.add(link["party_id"])
            elif kind in (None, "Unknown"):
                unknown_party = True
    return parties, unknown_party


def _assessment(rt: Runtime, application_id: str) -> tuple[list[dict[str, object]], bool]:
    from los.deadlines.ended_duties import lifecycle
    from los.deadlines.score_closure import denial_includes

    parties, unknown_party = consumers_of(rt, application_id)
    requests = rt.conn.execute(
        "SELECT id FROM credit_request WHERE application_id = ? ORDER BY rowid", (application_id,)
    ).fetchall()
    unresolved = not requests
    duties: list[dict[str, object]] = []
    state = None
    for request in requests:
        request_id = request["id"]
        outcome = effective_outcome(rt.conn, "AR-18", request_id)
        if outcome is None or outcome == "indeterminate":
            unresolved = True
        elif outcome in _NOTICE:
            unresolved |= unknown_party or not parties
            fingerprint = _fingerprint(rt, request_id)
            if state is None:
                state = lifecycle(rt, application_id)
            epoch = next(
                (
                    reinstated
                    for reinstated, denial in reversed(state.reversals)
                    if denial_includes(rt, application_id, denial, request_id)
                ),
                None,
            )
            reversal = {"reversal": epoch.event_id} if epoch is not None else {}
            for party_id in sorted(parties):
                basis = resolve(rt, application_id, request_id, party_id)
                notice_id = "N-13" if basis.route in {"n13_d", "n13_f"} else _NOTICE[outcome]
                selected = (
                    {name: _value(rt, "credit_score", basis.score_id, name) for name in _SCORE}
                    if basis.score_id
                    else None
                )
                duties.append(
                    {
                        "request_id": request_id,
                        "party_id": party_id,
                        "notice_id": notice_id,
                        "fingerprint": _digest({"request_basis": fingerprint, "selected_score": selected} | reversal),
                        "route": basis.route,
                        "basis_id": basis.evidence_event_id,
                    }
                )
    return duties, unresolved


def _duty(event: Event) -> ScoreDuty:
    payload = event.payload
    return ScoreDuty(
        event,
        payload["request_id"],
        payload["party_id"],
        payload["notice_id"],
        payload["fingerprint"],
        payload.get("route", "review"),
        payload.get("basis_id"),
    )


def registered_duties(rt: Runtime, application_id: str) -> list[ScoreDuty]:
    """Return all registered occurrences, including superseded occurrences."""
    return [_duty(event) for event in events_of(rt, application_id, OPENED)]


def register_duties(rt: Runtime, application_id: str) -> None:
    """Persist current duties once per uninterrupted assessment; safe to call repeatedly."""
    with transaction(rt.conn):
        duties, unresolved = _assessment(rt, application_id)
        signature = _digest({"duties": duties, "unresolved": unresolved})
        markers = events_of(rt, application_id, ASSESSED)
        marker = max(markers, key=lambda event: event.event_id) if markers else None
        if marker is None and not duties:
            return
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
            (d.request_id, d.party_id, d.notice_id, d.fingerprint, d.route, d.basis_id)
            for d in _active_for_marker(rt, application_id, marker)
        }
        for duty in duties:
            identity = (
                duty["request_id"],
                duty["party_id"],
                duty["notice_id"],
                duty["fingerprint"],
                duty["route"],
                duty["basis_id"],
            )
            if identity not in existing:
                record_event(
                    rt,
                    application_id,
                    OPENED,
                    by="score-duty-registry",
                    payload={**duty, "assessment_id": marker.event_id},
                )


def _identity(duty: ScoreDuty) -> dict[str, object]:
    return {
        "request_id": duty.request_id,
        "party_id": duty.party_id,
        "notice_id": duty.notice_id,
        "fingerprint": duty.fingerprint,
        "route": duty.route,
        "basis_id": duty.basis_id,
    }


def _active_for_marker(rt: Runtime, application_id: str, marker: Event) -> list[ScoreDuty]:
    retained = set(marker.payload.get("retained", []))
    return [
        d
        for d in registered_duties(rt, application_id)
        if d.trigger.event_id in retained or d.trigger.payload.get("assessment_id") == marker.event_id
    ]


def current_assessment(rt: Runtime, application_id: str) -> tuple[bool, set[str], list[ScoreDuty]]:
    """Return missing-evidence flag, applicable kinds and their current registered occurrences."""
    duties, unresolved = _assessment(rt, application_id)
    kinds = {duty["notice_id"] for duty in duties}
    markers = events_of(rt, application_id, ASSESSED)
    if not markers:
        return unresolved, kinds, []
    marker = max(markers, key=lambda event: event.event_id)
    if marker.payload.get("signature") != _digest({"duties": duties, "unresolved": unresolved}):
        return unresolved, kinds, []
    active = _active_for_marker(rt, application_id, marker)
    if {_digest(_identity(d)) for d in active} != {_digest(d) for d in duties} or len(active) != len(duties):
        return unresolved, kinds, []
    return unresolved, kinds, active


def active_duties(rt: Runtime, application_id: str) -> list[ScoreDuty]:
    """Return current registered duties; never create events on a read."""
    return current_assessment(rt, application_id)[2]


def current_duty_id(rt: Runtime, application_id: str, credit_request_id: str, party_id: str, notice_id: str) -> int:
    """Return the exact current trigger or refuse to attach proof to another duty."""
    register_duties(rt, application_id)
    matches = [
        duty.trigger.event_id
        for duty in active_duties(rt, application_id)
        if (duty.request_id, duty.party_id, duty.notice_id) == (credit_request_id, party_id, notice_id)
    ]
    if len(matches) != 1:
        raise ControlError("No exact current score notice duty exists for this request, consumer and notice.")
    return matches[0]

"""Validate request-scoped co-delivery of the flood and escrow notices."""

from __future__ import annotations

import hashlib
import json

from los.errors import LosError
from los.runtime import Runtime
from los.workflow.events import Event, events_of


def _same_scope(notice: str, data: dict, expected: dict) -> bool:
    if notice == "N-07":
        actual, wanted = data.get("escrow_collateral_ids"), expected.get("escrow_collateral_ids")
        return (
            isinstance(actual, list)
            and isinstance(wanted, list)
            and bool(actual)
            and all(isinstance(item, str) for item in actual)
            and set(actual) == set(wanted)
            and bool(data.get("required_properties") or data.get("conditional_properties"))
        )

    def footprint(snapshot):
        buildings = snapshot.get("flood_buildings")
        if not isinstance(buildings, list) or not buildings or any(not isinstance(item, dict) for item in buildings):
            return None
        keys = ("collateral_id", "structure_id", "flood_zone", "community_participates")
        return sorted(tuple(str(item.get(key)) for key in keys) for item in buildings)

    actual = footprint(data)
    return actual is not None and actual == footprint(expected)


def _communications(
    rt: Runtime, app: str, request_id: str, event: Event, notice: str, snapshot: dict
) -> list[tuple[str, int]] | None:
    ids = event.payload.get("communication_ids")
    method = event.payload.get("method")
    if (
        not isinstance(ids, list)
        or not ids
        or not all(isinstance(item, str) for item in ids)
        or len(set(ids)) != len(ids)
        or method not in {"in_person", "us_mail", "courier", "electronic"}
        or event.payload.get("notice_id") != notice
        or event.payload.get("sent_at") != event.occurred_at.isoformat()
    ):
        return None
    recipients = []
    for index, item in enumerate(ids):
        row = rt.conn.execute("SELECT * FROM communication WHERE communication_id = ?", (item,)).fetchone()
        if (
            row is None
            or row["application_id"] != app
            or row["template_id"] != notice
            or row["method"] != method
            or row["sent_at"] != event.payload["sent_at"]
            or row["is_copy"] != (0 if index == 0 else 1)
            or hashlib.sha256(row["content"].encode()).hexdigest() != row["content_sha256"]
        ):
            return None
        try:
            data = json.loads(row["data_snapshot"])
            if data.get("credit_request_id") != request_id or not _same_scope(notice, data, snapshot):
                return None
        except (ValueError, TypeError, AttributeError):
            return None
        recipients.append((row["recipient_party_id"], row["is_copy"]))
    return recipients if len(set(recipients)) == len(recipients) else None


def paired_escrow_delivery(rt: Runtime, app: str, request_id: str) -> tuple[Event, Event] | None:
    """Return the latest exact written N-06/N-07 pair for this credit request."""
    from los.notices.content import n06_data, n07_data
    from los.notices.render import render
    from los.notices.send import recipients_of

    try:
        expected06 = render("N-06", n06_data(rt, app, request_id)).data_snapshot
        expected07 = render("N-07", n07_data(rt, app, request_id)).data_snapshot
        expected_recipients = [(party, index > 0) for index, party in enumerate(recipients_of(rt, app))]
    except LosError:
        return None
    escrow_events = events_of(rt, app, "notice_sent:N-07")
    for n06 in reversed(events_of(rt, app, "notice_sent:N-06")):
        pair = n06.payload.get("flood_notice_pair_id")
        if not isinstance(pair, str) or not pair or n06.payload.get("credit_request_id") != request_id:
            continue
        borrower = _communications(rt, app, request_id, n06, "N-06", expected06)
        if borrower is None or borrower != expected_recipients:
            continue
        for n07 in reversed(escrow_events):
            if (
                n07.payload.get("flood_notice_pair_id") != pair
                or n07.payload.get("credit_request_id") != request_id
                or n07.occurred_at != n06.occurred_at
                or n07.payload.get("method") != n06.payload.get("method")
                or n06.payload.get("paired_communication_ids") != n07.payload.get("communication_ids")
                or n07.event_id >= n06.event_id
            ):
                continue
            if borrower == _communications(rt, app, request_id, n07, "N-07", expected07):
                return n06, n07
    return None


def completed_escrow_delivery(rt: Runtime, app: str) -> Event | None:
    """Return the completing event only when each known applicable request has a valid pair."""
    from los.deadlines.ended_duties import lifecycle
    from los.rules.flood_escrow_projection import request_escrow

    events = []
    reversal = lifecycle(rt, app).epoch
    requests = rt.conn.execute(
        "SELECT id FROM credit_request WHERE application_id = ? ORDER BY rowid", (app,)
    ).fetchall()
    for row in requests:
        projection = request_escrow(rt, row["id"])
        if projection.notice_required == "Unknown" or projection.unknown_notice:
            return None
        if projection.notice_required is True:
            pair = paired_escrow_delivery(rt, app, row["id"])
            if pair is None or (
                reversal is not None
                and (pair[0].occurred_at, pair[0].event_id) < (reversal.occurred_at, reversal.event_id)
            ):
                return None
            events.append(pair[0])
    return max(events, key=lambda event: (event.occurred_at, event.event_id), default=None)

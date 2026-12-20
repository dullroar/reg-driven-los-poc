"""Match grouped FCA disclosures to their current loan and cost evidence."""

import hashlib
import json

from los.errors import LosError
from los.notices.render import render
from los.rules.determinations import effective_outcome
from los.workflow.events import events_of

MATCH_FIELDS = (
    "credit_request_id",
    "closing_group_id",
    "eir_fingerprint",
    "eir",
    "stock",
    "charges",
    "stock_total",
    "charges_total",
)


def grouped_notice_status(rt, application_id, *, no_later_than=None):
    """When any group exists, assess each request with an applicable FCA disclosure."""
    from los.notices.content import n04_data
    from los.notices.send import recipients_of
    from los.services.closing_groups import group_cost_shares

    requests = rt.conn.execute("SELECT id FROM credit_request WHERE application_id=? ORDER BY rowid", (application_id,))
    groups = {row["id"]: group_cost_shares(rt, row["id"]) for row in requests}
    if not any(group.group_id for group in groups.values()):
        return None
    results = {}
    try:
        designated = recipients_of(rt, application_id)[0]
    except LosError:
        return {request_id: False for request_id in groups}
    for request_id, group in groups.items():
        if effective_outcome(rt.conn, "AR-09", request_id) == "not_required":
            continue
        results[request_id] = False
        if (
            group.status not in ("resolved", "not_grouped")
            or effective_outcome(rt.conn, "AR-09", request_id) != "required"
        ):
            continue
        try:
            expected = render("N-04", n04_data(rt, application_id, request_id)).data_snapshot
        except LosError:
            continue
        for event in reversed(events_of(rt, application_id, "notice_sent:N-04")):
            if no_later_than is not None:
                from zoneinfo import ZoneInfo

                from los.clock import INSTITUTION_ZONE

                if event.occurred_at.astimezone(ZoneInfo(INSTITUTION_ZONE)).date() > no_later_than:
                    continue
            if (
                event.payload.get("credit_request_id") != request_id
                or event.payload.get("closing_group_id") != group.group_id
                or event.payload.get("method") not in ("in_person", "us_mail", "courier", "electronic")
            ):
                continue
            ids = event.payload.get("communication_ids")
            if not isinstance(ids, list) or not ids or not isinstance(ids[0], str):
                continue
            comm = rt.conn.execute(
                "SELECT * FROM communication WHERE communication_id=? AND application_id=? AND template_id='N-04' "
                "AND is_copy=0",
                (ids[0], application_id),
            ).fetchone()
            if (
                comm is None
                or comm["recipient_party_id"] != designated
                or comm["method"] != event.payload["method"]
                or comm["sent_at"] != event.payload.get("sent_at")
            ):
                continue
            if hashlib.sha256(comm["content"].encode()).hexdigest() != comm["content_sha256"]:
                continue
            try:
                data = json.loads(comm["data_snapshot"])
            except (TypeError, ValueError):
                continue
            if isinstance(data, dict) and all(data.get(field) == expected.get(field) for field in MATCH_FIELDS):
                results[request_id] = True
                break
    return results

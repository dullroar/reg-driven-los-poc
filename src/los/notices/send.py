"""Send a notice and record the delivery (specification 3.10, N-R2, N-R3, RR-1).

One `communication` row for each recipient. The row keeps the exact rendered text and its hash, so the
notice can be shown again as it went out. After the rows are stored, one event records the send. The
event type comes from `data/reference/notices.csv` (`event_on_send`).

Receipt: `record_receipt` sets `received_at` once and records `notice_received:<ID>`. For an N-01 original
it also records EV-11 with `received_at` in its payload, at the time of receipt. The review window (DL-19)
and the services read the receipt of N-01 from that EV-11 event. The send event has no `received_at`.
"""

from __future__ import annotations

import csv
import hashlib
import json
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from los.calendars import presumed_receipt
from los.clock import INSTITUTION_ZONE
from los.db.connection import transaction
from los.deadlines.engine import applies, load_rules
from los.errors import ControlError, FactError, WorkflowError
from los.notices.render import render
from los.runtime import Runtime, on_startup
from los.spec import implements
from los.types import new_id
from los.workflow.events import REGISTERED_TYPES, events_of, record_event, register_event_type

METHODS = ("in_person", "us_mail", "courier", "electronic", "oral")
BASES = ("actual", "presumed")
RECEIPT_EVENT_OF_N01 = "EV-11"
NATURAL_PERSON_KIND = "individual"
DOCUMENTARY_PREVIEWS = {
    "N-14": "DL-35",
    "N-15": "DL-36",
    "N-16": "DL-37",
    "N-17": "DL-38",
    "N-18": "DL-39",
    "N-20": "DL-41",
}
# {notice: the deadline row whose `applies_when` says whether the notice applies}
APPLICABILITY_ROWS = {
    "N-04": "DL-24",
    "N-08-LE": "DL-01",
    "N-08-CD": "DL-05",
    "N-12": "DL-30",
    "N-13": "DL-30 score",
}


def load_notices(rt: Runtime) -> dict[str, dict[str, str]]:
    """Read `notices.csv`: `{notice_id: row}`."""
    path = rt.reference_dir / "notices.csv"
    with path.open(newline="", encoding="utf-8") as handle:
        return {row["spec_id"]: row for row in csv.DictReader(handle)}


@on_startup
def register_notice_event_types(rt: Runtime) -> None:
    """Register `notice_sent:<ID>` and `notice_received:<ID>` for every notice row."""
    for notice_id, row in load_notices(rt).items():
        for name in (f"notice_sent:{notice_id}", f"notice_received:{notice_id}"):
            if name not in REGISTERED_TYPES:
                register_event_type(name, f"{row['title']}: {name.split(':')[0].replace('_', ' ')}")


def _notice(rt: Runtime, notice_id: str) -> dict[str, str]:
    row = load_notices(rt).get(notice_id)
    if row is None:
        raise FactError(f"The notice '{notice_id}' is not in notices.csv.")
    register_notice_event_types(rt)
    return row


def _aware(value: datetime, what: str) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise FactError(f"{what} needs a UTC offset.")
    return value


def _is_natural_person(rt: Runtime, party_id: str) -> bool:
    """A party is a natural person unless its kind is on file and is not `individual` (the restrictive reading)."""
    fact = rt.store.get("party", party_id, "party_kind")
    return fact is None or fact.value == NATURAL_PERSON_KIND


@implements("N-R3")
def _consent_for(rt: Runtime, party_id: str, sent_at: datetime) -> str | None:
    """Return the ID of the E-SIGN consent that came before `sent_at`. Stop when a natural person has none."""
    if not _is_natural_person(rt, party_id):
        return None
    rows = rt.conn.execute(
        "SELECT e_consent_id, consented_at FROM e_consent WHERE party_id = ? ORDER BY consented_at", (party_id,)
    ).fetchall()
    before = [row["e_consent_id"] for row in rows if datetime.fromisoformat(row["consented_at"]) < sent_at]
    if not before:
        raise ControlError(
            f"The party '{party_id}' gave no E-SIGN consent before the electronic notice (N-R3).",
            spec_ids=("N-R3",),
        )
    return before[0]


def record_e_consent(rt: Runtime, party_id: str, consented_at: datetime, method: str, *, by: str) -> str:
    """Record that a party agreed to electronic delivery. Return the consent ID."""
    if not by or not method:
        raise FactError("An e-consent names the method and who recorded it.")
    _aware(consented_at, "The consent time")
    consent_id = new_id()
    with transaction(rt.conn):
        rt.conn.execute(
            "INSERT INTO e_consent (e_consent_id, party_id, consented_at, method, recorded_by) VALUES (?,?,?,?,?)",
            (consent_id, party_id, consented_at.isoformat(), method, by),
        )
    return consent_id


TERRITORY_ROLE = "territory_notice_institution"


def territory_recipients(rt: Runtime, application_id: str) -> list[str]:
    """Return each FCS institution identified for this application."""
    recipients = []
    for row in rt.conn.execute(
        "SELECT id, party_id FROM application_party WHERE application_id = ? ORDER BY id", (application_id,)
    ):
        role = rt.store.get("application_party", row["id"], "role")
        if role and role.value == TERRITORY_ROLE:
            kind = rt.store.get("party", row["party_id"], "party_kind")
            if not kind or kind.value != "legal_entity":
                raise ControlError("A territory notice institution must be a legal entity.", spec_ids=("N-11",))
            if row["party_id"] not in recipients:
                recipients.append(row["party_id"])
    if not recipients:
        raise ControlError("Identify the FCS institutions for the territory notice.", spec_ids=("N-11",))
    return recipients


def recipients_of(rt: Runtime, application_id: str) -> list[str]:
    """The designated recipient first, then the other primary applicants (N-R2).

    The designated recipient is `notice_recipient_party_id`. When it is not on file, it is the first party
    of the application that has the liability `primary`, else the first party.
    """
    rows = rt.conn.execute(
        "SELECT id, party_id FROM application_party WHERE application_id = ? ORDER BY id", (application_id,)
    ).fetchall()
    if not rows:
        raise FactError(f"The application '{application_id}' has no party.")
    primary = []
    borrower_parties = []
    for row in rows:
        role = rt.store.get("application_party", row["id"], "role")
        if role and role.value == TERRITORY_ROLE:
            continue
        borrower_parties.append(row["party_id"])
        liability = rt.store.get("application_party", row["id"], "liability")
        if liability is not None and liability.value == "primary" and row["party_id"] not in primary:
            primary.append(row["party_id"])
    fact = rt.store.get("application", application_id, "notice_recipient_party_id")
    if not borrower_parties:
        raise FactError("The application has no borrower notice recipient.")
    designated = str(fact.value) if fact is not None else (primary[0] if primary else borrower_parties[0])
    if designated not in borrower_parties:
        raise FactError("The designated borrower recipient is not a borrower party of this application.")
    return [designated, *[party_id for party_id in primary if party_id != designated]]


def _check_recipients(rt: Runtime, application_id: str, recipients: list[str]) -> None:
    if not recipients:
        raise FactError("A notice needs at least one recipient.", spec_ids=("N-R2",))
    if len(set(recipients)) != len(recipients):
        raise FactError("A recipient is named twice.", spec_ids=("N-R2",))
    for party_id in recipients:
        found = rt.conn.execute(
            "SELECT 1 FROM application_party WHERE application_id = ? AND party_id = ?", (application_id, party_id)
        ).fetchone()
        if found is None:
            raise FactError(f"The party '{party_id}' is not a party of the application '{application_id}'.")


@implements("N-04", "N-08", "AT-06")
def check_applies(rt: Runtime, application_id: str, notice_id: str) -> None:
    """Stop with `WorkflowError` when the determinations say that the notice does not apply.

    The test is the `applies_when` test of the deadline row of the notice. The list of applicable notices
    calls this function too. A missing or `indeterminate` determination does not stop the send (DT-1).
    """
    row_id = APPLICABILITY_ROWS.get(notice_id)
    if row_id is None:
        return
    if notice_id in ("N-12", "N-13"):
        from los.deadlines.score_duties import active_duties

        if any(duty.notice_id == notice_id for duty in active_duties(rt, application_id)):
            return  # A verified (f) route may use N-13 even when AR-18 has a request-wide N-12 outcome.
    for rule in load_rules(rt.reference_dir):
        if rule.spec_id == row_id and not applies(rt, application_id, rule):
            raise WorkflowError(
                f"The notice {notice_id} does not apply to this application: it needs {', '.join(rule.applies_when)}.",
                spec_ids=(notice_id,),
            )


@implements("N-R2")
def send_notice(
    rt: Runtime,
    application_id: str,
    notice_id: str,
    *,
    recipient_party_ids: list[str],
    method: str,
    by: str,
    data: dict[str, Any],
    data_by_recipient: dict[str, dict[str, Any]] | None = None,
    sent_at: datetime | None = None,
    event_details: dict[str, Any] | None = None,
) -> list[str]:
    """Render a notice, store one communication for each recipient and record the send event once.

    The first recipient is the designated one and gets the original. The others get copies (N-R2). An
    electronic notice to a natural person needs an e-consent dated before `sent_at` (N-R3). Nothing is
    stored when one check fails. When `data_by_recipient` is supplied, it must name every recipient exactly;
    its values replace `data` for rendering. Return the communication IDs in recipient order.
    """
    if method not in METHODS:
        raise FactError(f"'{method}' is not a delivery method. The methods are: {', '.join(METHODS)}.")
    if notice_id in {"N-01", "N-02", "N-05", "N-06", "N-07", "N-09", "N-08-LE", "N-08-CD"} and method == "oral":
        raise ControlError(f"{notice_id} requires written delivery.", spec_ids=(notice_id,))
    if not by:
        raise FactError("Say who sent the notice (by).")
    row = _notice(rt, notice_id)
    if notice_id in DOCUMENTARY_PREVIEWS:
        raise ControlError(
            "This fictional example cannot be sent or used as provision evidence.", spec_ids=(notice_id,)
        )
    check_applies(rt, application_id, notice_id)
    recipients = list(recipient_party_ids)
    if notice_id == "N-11" and recipients != territory_recipients(rt, application_id):
        raise ControlError("Send N-11 to the identified FCS institutions.", spec_ids=("N-11",))
    _check_recipients(rt, application_id, recipients)
    if data_by_recipient is not None and set(data_by_recipient) != set(recipients):
        raise FactError("Recipient-specific notice data must name exactly the notice recipients.")
    now = rt.clock.now()
    when = _aware(sent_at if sent_at is not None else now, "The send time")
    if notice_id in {"N-08-LE", "N-08-CD"}:
        issued = when.astimezone(ZoneInfo(INSTITUTION_ZONE)).date().isoformat()
        data = {**data, "date_issued": issued}
        if data_by_recipient is not None:
            data_by_recipient = {
                party: {**values, "date_issued": issued} for party, values in data_by_recipient.items()
            }
    consents: dict[str, str | None] = {
        party_id: _consent_for(rt, party_id, when) if method == "electronic" else None for party_id in recipients
    }
    rendered_by_recipient = {
        party_id: render(notice_id, data if data_by_recipient is None else data_by_recipient[party_id])
        for party_id in recipients
    }
    ids = [new_id() for _ in recipients]
    with transaction(rt.conn):
        for index, (communication_id, party_id) in enumerate(zip(ids, recipients, strict=True)):
            rendered = rendered_by_recipient[party_id]
            rt.conn.execute(
                "INSERT INTO communication (communication_id, application_id, template_id, template_version,"
                " recipient_party_id, is_copy, method, sent_at, e_consent_id, content, content_sha256,"
                " data_snapshot, retention_class, created_at, created_by) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    communication_id,
                    application_id,
                    notice_id,
                    rendered.template_version,
                    party_id,
                    0 if index == 0 else 1,
                    method,
                    when.isoformat(),
                    consents[party_id],
                    rendered.text,
                    hashlib.sha256(rendered.text.encode("utf-8")).hexdigest(),
                    json.dumps(rendered.data_snapshot, sort_keys=True),
                    row["retention_class"],
                    now.isoformat(),
                    by,
                ),
            )
        record_event(
            rt,
            application_id,
            row["event_on_send"],
            by=by,
            occurred_at=when,
            payload={
                **(event_details or {}),
                "notice_id": notice_id,
                "communication_ids": ids,
                "sent_at": when.isoformat(),
                "method": method,
            },
        )
    return ids


def request_consummated_before(
    rt: Runtime, application_id: str, request_id: str, when: datetime, *, known_at: datetime | None = None
) -> bool:
    """Establish consummation for this request without borrowing a sibling's event."""
    knowledge_time = known_at or when
    for event in events_of(rt, application_id, "EV-16"):
        if event.occurred_at > when or event.recorded_at > knowledge_time:
            continue
        results = event.payload.get("tolerance_results")
        if isinstance(results, dict):
            if request_id in results:
                return True
            continue
        scope = event.payload.get("credit_request_id") or event.payload.get("subject_id")
        if scope == request_id:
            return True
        requests = {
            row["id"]
            for row in rt.conn.execute("SELECT id FROM credit_request WHERE application_id = ?", (application_id,))
        }
        if scope in requests:
            continue
        if scope is not None and scope != application_id:
            raise FactError("The consummation event has invalid credit request scope.")
        if requests != {request_id}:
            raise FactError("The consummation event needs credit request scope.")
        return True
    return False


def _corrected_cd_receipt(rt: Runtime, communication_id: str, comm, received_at: datetime) -> dict | None:
    """Verify the recorded correction decision against the send and earlier disclosure."""
    sends = events_of(rt, comm["application_id"], "notice_sent:N-08-CD")

    def matching(identifier):
        return [
            event
            for event in sends
            if isinstance(event.payload.get("communication_ids"), list)
            and identifier in event.payload["communication_ids"]
        ]

    def snapshot_of(row):
        stored = json.loads(row["data_snapshot"])
        if not isinstance(stored, dict):
            raise ValueError("invalid snapshot")
        return stored

    def verified_send(row, candidates, request):
        sent_at = datetime.fromisoformat(row["sent_at"])
        content_hash = hashlib.sha256(row["content"].encode()).hexdigest()
        if (
            len(candidates) != 1
            or candidates[0].occurred_at != sent_at
            or candidates[0].payload.get("method") != row["method"]
            or candidates[0].payload.get("credit_request_id") != request
            or row["content_sha256"] != content_hash
        ):
            raise ValueError("invalid send evidence")
        return candidates[0]

    try:
        current_snapshot = snapshot_of(comm)
        correction = current_snapshot.get("correction")
        candidates = matching(communication_id)
        if correction is None and all(event.payload.get("correction") is None for event in candidates):
            return None
        request = current_snapshot.get("credit_request_id")
        if not isinstance(request, str) or not request or not isinstance(correction, dict):
            raise ValueError("missing correction request")
        previous_id = correction.get("previous_communication_id")
        if not isinstance(previous_id, str) or not previous_id or type(correction.get("new_wait_required")) is not bool:
            raise ValueError("missing correction decision")
        current = verified_send(comm, candidates, request)
        if current.payload.get("correction") != correction:
            raise ValueError("the correction decision does not match")
        earlier = rt.conn.execute(
            "SELECT * FROM communication WHERE communication_id = ? AND application_id = ?"
            " AND template_id = 'N-08-CD' AND is_copy = 0",
            (previous_id, comm["application_id"]),
        ).fetchone()
        if earlier is None or snapshot_of(earlier).get("credit_request_id") != request:
            raise ValueError("missing earlier disclosure")
        previous = verified_send(earlier, matching(previous_id), request)
        if (previous.occurred_at, previous.event_id) >= (current.occurred_at, current.event_id):
            raise ValueError("invalid disclosure order")
        zone = ZoneInfo(INSTITUTION_ZONE)
        if received_at.astimezone(zone).date() < current.occurred_at.astimezone(zone).date():
            raise ValueError("receipt is before the correction was sent")
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        raise FactError("The corrected Closing Disclosure needs matching send evidence.") from exc
    if correction["new_wait_required"] and not request_consummated_before(
        rt, comm["application_id"], request, received_at, known_at=rt.clock.now()
    ):
        return {"credit_request_id": request, "previous_communication_id": previous_id}
    return None


def record_receipt(
    rt: Runtime, communication_id: str, received_at: datetime, basis: str, *, by: str, note: str = ""
) -> None:
    """Record the receipt of a communication, once. `basis` is `actual` or `presumed` (3.10)."""
    if basis not in BASES:
        raise FactError(f"'{basis}' is not a receipt basis. The bases are: {', '.join(BASES)}.")
    if not by:
        raise FactError("Say who recorded the receipt (by).")
    _aware(received_at, "The receipt time")
    comm = rt.conn.execute(
        "SELECT application_id, template_id, received_at, sent_at, method, is_copy,"
        " content, content_sha256, data_snapshot FROM communication WHERE communication_id = ?",
        (communication_id,),
    ).fetchone()
    if comm is None:
        raise FactError(f"The communication '{communication_id}' does not exist.")
    if comm["received_at"] is not None:
        raise ControlError("The receipt of this communication is recorded already.")
    notice_id = comm["template_id"]
    if notice_id in {"N-08-LE", "N-08-CD"} and basis == "presumed":
        if comm["method"] == "in_person":
            raise FactError("An in-person TRID disclosure requires actual receipt.", spec_ids=("CAL-2",))
        zone = ZoneInfo(INSTITUTION_ZONE)
        sent_day = datetime.fromisoformat(comm["sent_at"]).astimezone(zone).date()
        expected = presumed_receipt(sent_day, rt.calendars)
        if received_at.astimezone(zone).date() != expected:
            raise FactError(f"The presumed receipt date is {expected}.", spec_ids=("CAL-2",))
    row = _notice(rt, notice_id)
    payload = {
        "notice_id": notice_id,
        "communication_id": communication_id,
        "received_at": received_at.isoformat(),
        "receipt_basis": basis,
        **({"receipt_note": note} if note else {}),
    }
    with transaction(rt.conn):
        corrected = (
            _corrected_cd_receipt(rt, communication_id, comm, received_at)
            if notice_id == "N-08-CD" and not comm["is_copy"]
            else None
        )
        updated = rt.conn.execute(
            "UPDATE communication SET received_at = ?, receipt_basis = ?"
            " WHERE communication_id = ? AND received_at IS NULL",
            (received_at.isoformat(), basis, communication_id),
        )
        if updated.rowcount != 1:
            raise ControlError("The receipt of this communication is recorded already.")
        record_event(
            rt, comm["application_id"], row["event_on_receipt"], by=by, occurred_at=received_at, payload=payload
        )
        if notice_id == "N-01" and not comm["is_copy"]:
            record_event(
                rt, comm["application_id"], RECEIPT_EVENT_OF_N01, by=by, occurred_at=received_at, payload=payload
            )
        if corrected is not None:
            from los.deadlines.trid import CORRECTED_CD_RECEIVED

            record_event(
                rt,
                comm["application_id"],
                CORRECTED_CD_RECEIVED,
                by=by,
                occurred_at=received_at,
                payload={**payload, **corrected},
            )

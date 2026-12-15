"""Map one recipient's linked electronic-consent evidence without compliance conclusions."""

import json
import sqlite3
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.review.snapshot import _instant, _ref
from los.suite_data import read_los_policy_adoption
from los.workflow.events import events_of


def consent_case(rt, application, request, trid, request_ref, now, secret):
    """Require one request-scoped electronic disclosure and linked recipient consent."""
    if trid is None:
        return None
    try:
        rows = rt.conn.execute(
            "SELECT communication_id, recipient_party_id, template_id, sent_at, created_at, data_snapshot "
            "FROM communication WHERE application_id=? AND template_id IN ('N-08-LE','N-08-CD') "
            "AND is_copy=0 AND method='electronic'",
            (application,),
        ).fetchall()
        if len(rows) != 1:
            return None
        row = rows[0]
        data = json.loads(row["data_snapshot"])
        sent, recorded = _instant(row["sent_at"]), _instant(row["created_at"])
        section = "loan_estimate" if row["template_id"] == "N-08-LE" else "closing_disclosure"
        if (
            data.get("credit_request_id") != request
            or not sent <= recorded <= now
            or trid[0]["case"].get(section, {}).get("delivery_method") != "electronic"
        ):
            return None
        event_type = "EV-05" if section == "loan_estimate" else "notice_sent:N-08-CD"
        sends = [
            e
            for e in events_of(rt, application, event_type)
            if row["communication_id"] in e.payload.get("communication_ids", [])
            and e.occurred_at == sent
            and e.occurred_at <= e.recorded_at <= now
        ]
        if len(sends) != 1:
            return None
        person = rt.store.get("party", row["recipient_party_id"], "party_kind")
        if not person or person.value != "individual" or _instant(person.collected_at) > sent:
            return None
        links = rt.conn.execute(
            "SELECT e.evidence_id, e.occurred_at, e.recorded_at, e.evidence FROM electronic_delivery_evidence e "
            "JOIN communication_electronic_evidence c ON c.evidence_id=e.evidence_id "
            "WHERE c.communication_id=? AND e.application_id=? AND e.party_id=? AND e.kind='consumer_consent'",
            (row["communication_id"], application, row["recipient_party_id"]),
        ).fetchall()
        if len(links) != 1:
            return None
        consent = links[0]
        details = json.loads(consent["evidence"])
        given, collected = _instant(consent["occurred_at"]), _instant(consent["recorded_at"])
        confirmed = _instant(details["confirmation_at"])
        if (
            details.get("affirmative") is not True
            or details.get("electronic_confirmation") is not True
            or not given <= confirmed <= collected <= sent
            or confirmed >= sent
        ):
            return None
        zone = ZoneInfo(INSTITUTION_ZONE)
        day = lambda value: value.astimezone(zone).date().isoformat()  # noqa: E731
        clock = lambda value: value.astimezone(zone).strftime("%H:%M")  # noqa: E731
        case = {
            "review_date": day(now),
            "recipient_is_individual": True,
            "consent": {
                "given": True,
                "affirmative": True,
                "date": day(given),
                "time": clock(given),
                "electronic_confirmation": True,
                "confirmation_date": day(confirmed),
                "confirmation_time": clock(confirmed),
            },
        }
        evidence = []

        def proof(field, source, effective, at, *, source_type="record", event="other", unit="none"):
            evidence.append(
                {
                    "domain": "esign",
                    "field": field,
                    "subject_ref": request_ref,
                    "request_ref": request_ref,
                    "source_type": source_type,
                    "source_ref": _ref(secret, "esign-source", str(source)),
                    "source_version": _ref(secret, "esign-version", str(source)),
                    "effective_at": effective.isoformat(),
                    "recorded_at": at.isoformat(),
                    "event": event,
                    "purpose": "other",
                    "meaning": "other",
                    "unit": unit,
                }
            )

        proof("/review_date", "clock:" + now.isoformat(), now, now, source_type="derived", event="review", unit="date")
        proof(
            "/recipient_is_individual",
            "fact:" + str(person.fact_id),
            _instant(person.collected_at),
            _instant(person.collected_at),
        )
        for field in case["consent"]:
            effective = confirmed if field.startswith("confirmation_") else given
            proof(
                "/consent/" + field,
                "evidence:" + consent["evidence_id"],
                effective,
                collected,
                source_type="attestation",
                unit="date" if field in ("date", "confirmation_date") else "none",
            )
        _withdrawal(rt, application, row["recipient_party_id"], row["template_id"], confirmed, now, case, proof)
        if trid[0]["case"].get("consumer_purpose") is True:
            case["primary_purpose"] = "personal_family_household"
            fact = next(e for e in trid[1] if e["field"] == "/consumer_purpose")
            evidence.append({**fact, "domain": "esign", "field": "/primary_purpose", "meaning": "other"})
        return {"domain": "esign", "state": "ready", "case": case}, evidence
    except (KeyError, TypeError, ValueError):
        return None


def _withdrawal_policy(rt, received):
    """Preserve the historical path and require the selected current D04 receipt/effect policy."""
    selected = read_los_policy_adoption(
        rt.conn,
        "lender.d04.separate_receipt_effect",
        received.astimezone(ZoneInfo(INSTITUTION_ZONE)).date(),
        unit="none",
        selector="receipt_date",
        value_type="text",
    )
    return selected.status == "before_adoption" or (
        selected.status == "active"
        and selected.selected is not None
        and selected.selected.value
        == "Record withdrawal receipt and effect separately for each person and document class."
    )


def _withdrawal(rt, application, party, notice, confirmed, now, case, proof):
    """Use only an explicit receipt/effect attestation for this recipient and notice."""
    try:
        rows = rt.conn.execute(
            "SELECT evidence_id, occurred_at, recorded_at, "
            "json_extract(evidence, '$.notice_ids') AS notice_ids, "
            "json_extract(evidence, '$.received_at') AS received_at, "
            "json_extract(evidence, '$.effective_at') AS effective_at "
            "FROM electronic_delivery_evidence WHERE application_id=? AND party_id=? AND kind='withdrawal'",
            (application, party),
        ).fetchall()
        rows = [row for row in rows if _instant(row["recorded_at"]) <= now]
        if len(rows) != 1:
            return
        row = rows[0]
        scope = json.loads(row["notice_ids"])
        received, effective, recorded = (_instant(row[key]) for key in ("received_at", "effective_at", "recorded_at"))
        if (
            not isinstance(scope, list)
            or notice not in scope
            or not all(isinstance(item, str) for item in scope)
            or received != _instant(row["occurred_at"])
            or not confirmed <= received <= effective <= recorded <= now
            or not _withdrawal_policy(rt, received)
        ):
            return
        zone = ZoneInfo(INSTITUTION_ZONE)
        case["withdrawal"] = {
            "withdrew": True,
            "received_date": received.astimezone(zone).date().isoformat(),
            "effective_date": effective.astimezone(zone).date().isoformat(),
        }
        for field in case["withdrawal"]:
            at = effective if field == "effective_date" else received
            proof(
                "/withdrawal/" + field,
                "withdrawal:" + row["evidence_id"],
                at,
                recorded,
                source_type="attestation",
                unit="date" if field.endswith("date") else "none",
            )
    except (AttributeError, KeyError, TypeError, ValueError, sqlite3.Error):
        return

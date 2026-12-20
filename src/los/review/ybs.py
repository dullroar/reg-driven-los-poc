"""Map one documented YBS experience observation with actual loan timing."""

from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.errors import FactError
from los.review.snapshot import _instant, _ref
from los.services.facts import _escrow_document
from los.suite_data import read_los_policy_adoption


def experience_case(rt, application, request, request_ref, now, secret):
    """Return a case and provenance, or None if the narrow mapping is not proved.

    A planned date is never sent as an origination date. Multiple primary
    obligors and unsupported entity attribution stay outside this mapping.
    """
    try:
        observed = rt.store.get("credit_request", request, "ybs_experience_evidence")
        if not observed or not isinstance(observed.value, dict):
            return None
        value = observed.value
        if (
            value.get("application_id") != application
            or value.get("request_id") != request
            or value.get("evidence_status") != "attested_only"
            or value.get("policy_date_status") != "planned_only"
            or observed.source != "document"
            or observed.verification_status != "stated"
            or observed.supporting_document_id != value.get("document_id")
        ):
            return None
        when = _instant(value["observed_at"])
        recorded = _instant(observed.collected_at)
        if when > now or recorded > now or recorded < when:
            return None
        links = rt.conn.execute(
            "SELECT id, party_id FROM application_party WHERE application_id=? ORDER BY rowid", (application,)
        ).fetchall()
        primary = []
        for link in links:
            facts = [
                rt.store.get("application_party", link["id"], name) for name in ("role", "liability", "signs_note")
            ]
            if any(f is None for f in facts):
                return None
            if (
                facts[0].value in {"applicant", "co_applicant", "borrower", "co_borrower"}
                and facts[1].value == "primary"
                and facts[2].value is True
            ):
                primary.append((link, facts))
        if len(primary) != 1:
            return None
        link, facts = primary[0]
        subject = link["party_id"]
        if link["id"] != value.get("application_party_id") or subject != value.get("subject_id"):
            return None
        kind = rt.store.get("party", subject, "party_kind")
        planned = rt.store.get("credit_request", request, "expected_closing_date")
        if not kind or kind.value != "individual" or not planned:
            return None
        ids = ["role_fact_id", "liability_fact_id", "signs_note_fact_id", "party_kind_fact_id", "planned_date_fact_id"]
        if [f.fact_id for f in (*facts, kind, planned)] != [value.get(k) for k in ids]:
            return None
        if any(_instant(f.collected_at) > when for f in (*facts, kind, planned)):
            return None
        if _escrow_document(rt, application, value["document_id"], when) != value.get("document_versions"):
            return None
        loans = rt.conn.execute("SELECT id FROM loan WHERE credit_request_id=?", (request,)).fetchall()
        if len(loans) != 1:
            return None
        origin = rt.store.get("loan", loans[0]["id"], "consummated_at")
        if not origin or not isinstance(origin.value, datetime) or origin.value.utcoffset() is None:
            return None
        if origin.value > now or _instant(origin.collected_at) > now:
            return None
        if _escrow_document(rt, application, value["document_id"], origin.value) != value.get("document_versions"):
            return None
        zone = ZoneInfo(INSTITUTION_ZONE)
        origin_day = origin.value.astimezone(zone).date()
        if origin_day.isoformat() != value.get("planned_origination_date") or planned.value != origin_day:
            return None
        adoption = read_los_policy_adoption(
            rt.conn,
            "lender.d06.experience_range_review",
            origin_day,
            unit="none",
            selector="origination_date",
            value_type="text",
        )
        selected = adoption.selected
        fields = ("bundle_id", "key", "row_id", "source", "as_of", "start", "end")
        if (
            adoption.status != "active"
            or selected is None
            or value.get("policy_selection") != {field: getattr(selected, field) for field in fields}
        ):
            return None
        early, late = date.fromisoformat(value["earliest_start"]), date.fromisoformat(value["latest_start"])
        if early > late or late > origin_day or late > when.astimezone(zone).date():
            return None
        subject_ref = _ref(secret, "subject", subject)
        case = {
            "evaluation_date": now.astimezone(zone).date().isoformat(),
            "loan_origination_date": origin_day.isoformat(),
            "primary_obligor_ids": [subject_ref],
            "subjects": [{"id": subject_ref, "type": "person"}],
        }
        producer = rt.store.get("party", subject, "produces_agricultural_products")
        if producer and producer.value == "Y" and _instant(producer.collected_at) <= origin.value:
            case["subjects"][0]["is_agricultural_producer"] = True
        supplement = {
            "experience": [
                {"subject_ref": subject_ref, "earliest_start": early.isoformat(), "latest_start": late.isoformat()}
            ]
        }
        evidence = []

        def proof(field, fact, effective, *, unit="none", source_type="record", event="other"):
            source = str(fact.fact_id) if fact else now.isoformat()
            evidence.append(
                {
                    "domain": "ybs",
                    "field": field,
                    "subject_ref": subject_ref,
                    "request_ref": request_ref,
                    "source_type": source_type,
                    "source_ref": _ref(secret, "fact", source),
                    "source_version": _ref(secret, "fact-version", source),
                    "effective_at": effective.isoformat(),
                    "recorded_at": fact.collected_at if fact else now.isoformat(),
                    "event": event,
                    "purpose": "other",
                    "meaning": "other",
                    "unit": unit,
                }
            )

        proof("/evaluation_date", None, now, unit="date", source_type="derived", event="review")
        proof("/loan_origination_date", origin, origin.value, unit="date")
        proof("/primary_obligor_ids/0", facts[2], _instant(facts[2].collected_at))
        proof("/subjects/0/id", kind, _instant(kind.collected_at))
        proof("/subjects/0/type", kind, _instant(kind.collected_at))
        if "is_agricultural_producer" in case["subjects"][0]:
            proof("/subjects/0/is_agricultural_producer", producer, _instant(producer.collected_at))
        proof("/supplement/experience/0/subject_ref", observed, when, source_type="attestation")
        proof(
            "/supplement/experience/0/earliest_start",
            observed,
            datetime.combine(early, time.min, zone),
            unit="date",
            source_type="attestation",
        )
        proof(
            "/supplement/experience/0/latest_start",
            observed,
            datetime.combine(late, time.min, zone),
            unit="date",
            source_type="attestation",
        )
        return {"domain": "ybs", "state": "ready", "case": case, "supplement": supplement}, evidence
    except (FactError, KeyError, TypeError, ValueError):
        return None

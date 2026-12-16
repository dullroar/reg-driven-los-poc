"""Project a proved residential mortgage exception without borrower status."""

from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.review.snapshot import _instant, _ref
from los.workflow.events import events_of


def mortgage_case(trid, hpml, request_ref, now, secret):
    """Use only the same request's actual real-property, dwelling and lien evidence."""
    if trid is None or hpml is None:
        return None
    try:
        trid_slot, trid_evidence = trid
        hpml_slot, hpml_evidence = hpml
        if trid_slot.get("domain") != "trid" or trid_slot.get("state") != "ready":
            return None
        if hpml_slot.get("domain") != "hpml" or hpml_slot.get("state") != "ready":
            return None
        tc, hc = trid_slot["case"], hpml_slot["case"]
        if (
            tc.get("secured_by_real_property_or_cooperative_unit") is not True
            or hc.get("secured_by_principal_dwelling") is not True
            or type(hc.get("units")) is not int
            or not 1 <= hc["units"] <= 4
            or hc.get("lien_position") not in ("first", "subordinate")
        ):
            return None

        def one(records, domain, field):
            found = [item for item in records if item.get("domain") == domain and item.get("field") == field]
            if len(found) != 1:
                raise ValueError("missing or ambiguous source")
            item = found[0]
            if item.get("subject_ref") != request_ref or item.get("request_ref") != request_ref:
                raise ValueError("source scope mismatch")
            effective_at, recorded_at = _instant(item["effective_at"]), _instant(item["recorded_at"])
            if effective_at > recorded_at or recorded_at > now:
                raise ValueError("source chronology invalid")
            if not item.get("source_ref") or not item.get("source_version"):
                raise ValueError("source identity missing")
            return item

        sources = [
            one(trid_evidence, "trid", "/secured_by_real_property_or_cooperative_unit"),
            one(hpml_evidence, "hpml", "/secured_by_principal_dwelling"),
            one(hpml_evidence, "hpml", "/units"),
            one(hpml_evidence, "hpml", "/lien_position"),
        ]
        clock = one(trid_evidence, "trid", "/review_date")
        if (
            clock.get("event") != "review"
            or clock.get("unit") != "date"
            or tc.get("review_date") != now.astimezone(ZoneInfo(INSTITUTION_ZONE)).date().isoformat()
            or _instant(clock["effective_at"]) != now
            or _instant(clock["recorded_at"]) != now
        ):
            return None
        effective = max(_instant(item["effective_at"]) for item in sources)
        recorded = max(_instant(item["recorded_at"]) for item in sources)
        identity = "|".join(item["source_ref"] + ":" + item["source_version"] for item in sources)
        evidence = [
            {**clock, "domain": "mla", "field": "/review_date", "meaning": "other"},
            {
                "domain": "mla",
                "field": "/case_id",
                "subject_ref": request_ref,
                "request_ref": request_ref,
                "source_type": "derived",
                "source_ref": _ref(secret, "request-id", request_ref),
                "source_version": _ref(secret, "request-id-version", request_ref),
                "effective_at": now.isoformat(),
                "recorded_at": now.isoformat(),
                "event": "other",
                "purpose": "other",
                "meaning": "other",
                "unit": "none",
            },
            {
                "domain": "mla",
                "field": "/secured_by_dwelling",
                "subject_ref": request_ref,
                "request_ref": request_ref,
                "source_type": "derived",
                "source_ref": _ref(secret, "mla-mortgage", identity),
                "source_version": _ref(secret, "mla-mortgage-version", identity),
                "effective_at": effective.isoformat(),
                "recorded_at": recorded.isoformat(),
                "event": "other",
                "purpose": "other",
                "meaning": "other",
                "unit": "none",
            },
        ]
        case = {"case_id": request_ref, "review_date": tc["review_date"], "secured_by_dwelling": True}
        return {"domain": "mla", "state": "ready", "case": case}, evidence
    except (KeyError, TypeError, ValueError):
        return None


def bind_simulated_subjects(rt, application, request, request_ref, now, secret, mla):
    """Bind complete primary-person identities without projecting simulated status.

    The native schema cannot label a simulated check. Do not translate it to a
    real source, status, or safe harbor. The local events retain that label.
    """
    if mla is None:
        return
    try:
        loans = rt.conn.execute("SELECT id FROM loan WHERE credit_request_id=?", (request,)).fetchall()
        if len(loans) != 1:
            return
        origin = rt.store.get("loan", loans[0]["id"], "consummated_at")
        closes = [
            event for event in events_of(rt, application, "EV-16") if event.occurred_at <= event.recorded_at <= now
        ]
        if not origin or len(closes) != 1 or origin.value != closes[0].occurred_at:
            return
        cutoff = origin.value
        links = rt.conn.execute(
            "SELECT id, party_id FROM application_party WHERE application_id=?", (application,)
        ).fetchall()
        people = {}
        for link in links:
            role = rt.store.get("application_party", link["id"], "role")
            liability = rt.store.get("application_party", link["id"], "liability")
            if not role or not liability or max(_instant(role.collected_at), _instant(liability.collected_at)) > cutoff:
                return
            if (
                role.value not in {"applicant", "co_applicant", "borrower", "co_borrower"}
                or liability.value != "primary"
            ):
                continue
            kind = rt.store.get("party", link["party_id"], "party_kind")
            if (
                not kind
                or kind.value != "individual"
                or _instant(kind.collected_at) > cutoff
                or link["party_id"] in people
            ):
                return
            people[link["party_id"]] = (role, liability, kind)
        if not people:
            return
        checks = [
            event
            for event in events_of(rt, application, "mla_check_attested_draft")
            if event.payload.get("credit_request_id") == request
            and event.payload.get("party_id") in people
            and event.occurred_at <= event.recorded_at < cutoff
        ]
        selected = {}
        for party in people:
            related = [event for event in checks if event.payload.get("party_id") == party]
            if not related:
                return
            event = max(related, key=lambda item: (item.recorded_at, item.event_id))
            if (
                event.payload.get("method") != "simulation"
                or not event.evidence_document_ids
                or any(
                    not rt.conn.execute("SELECT 1 FROM document WHERE id=?", (doc,)).fetchone()
                    for doc in event.evidence_document_ids
                )
            ):
                return
            selected[party] = event
        entries = sorted((_ref(secret, "mla-person", f"{request_ref}:{party}"), party) for party in people)
        case, evidence = mla
        case["case"]["borrowers"] = [{"id": ref} for ref, _ in entries]
        for index, (person_ref, party) in enumerate(entries):
            event = selected[party]
            identifiers = ":".join(str(f.fact_id) for f in people[party]) + f":{event.event_id}"
            recorded = max([_instant(f.collected_at) for f in people[party]] + [event.recorded_at])
            evidence.append(
                {
                    "domain": "mla",
                    "field": f"/borrowers/{index}/id",
                    "subject_ref": person_ref,
                    "request_ref": request_ref,
                    "source_type": "derived",
                    "source_ref": _ref(secret, "mla-source", identifiers),
                    "source_version": _ref(secret, "mla-source-version", identifiers),
                    "effective_at": recorded.isoformat(),
                    "recorded_at": recorded.isoformat(),
                    "event": "other",
                    "purpose": "other",
                    "meaning": "other",
                    "unit": "none",
                }
            )
    except (KeyError, TypeError, ValueError):
        return

"""Map recorded eligibility facts for one primary borrower and decision."""

from datetime import datetime
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.review.snapshot import _instant, _ref


def eligibility_case(rt, application, request, request_ref, now, secret):
    """Leave the relied eligibility path and absent borrower facts unresolved."""
    try:
        requests = rt.conn.execute("SELECT id FROM credit_request WHERE application_id=?", (application,)).fetchall()
        decisions = rt.conn.execute(
            "SELECT id, created_at FROM credit_decision WHERE application_id=?", (application,)
        ).fetchall()
        links = rt.conn.execute(
            "SELECT id, party_id FROM application_party WHERE application_id=?", (application,)
        ).fetchall()
        if len(requests) != 1 or requests[0]["id"] != request or len(decisions) != 1:
            return None
        get = rt.store.get
        decided = get("credit_decision", decisions[0]["id"], "decided_at")
        if (
            not decided
            or not isinstance(decided.value, datetime)
            or decided.value.utcoffset() is None
            or decided.value > now
            or _instant(decided.collected_at) > now
            or _instant(decisions[0]["created_at"]) > now
        ):
            return None
        primary = []
        for link in links:
            role = get("application_party", link["id"], "role")
            liability = get("application_party", link["id"], "liability")
            signs = get("application_party", link["id"], "signs_note")
            if (
                not role
                or not liability
                or not signs
                or any(_instant(x.collected_at) > decided.value for x in (role, liability, signs))
            ):
                return None
            if (
                role.value in {"applicant", "co_applicant", "borrower", "co_borrower"}
                and liability.value == "primary"
                and signs.value is True
            ):
                primary.append(link)
        if len(primary) != 1:
            return None
        party = primary[0]["party_id"]
        zone = ZoneInfo(INSTITUTION_ZONE)
        case = {"transaction_date": decided.value.astimezone(zone).date().isoformat()}
        evidence = []

        def proof(field, fact, effective, *, unit="none"):
            evidence.append(
                {
                    "domain": "elig",
                    "field": "/" + field,
                    "subject_ref": request_ref,
                    "request_ref": request_ref,
                    "source_type": "record",
                    "source_ref": _ref(secret, "fact", str(fact.fact_id)),
                    "source_version": _ref(secret, "fact-version", str(fact.fact_id)),
                    "effective_at": effective.isoformat(),
                    "recorded_at": fact.collected_at,
                    "event": "other",
                    "purpose": "other",
                    "meaning": "other",
                    "unit": unit,
                }
            )

        proof("transaction_date", decided, decided.value, unit="date")
        kind = get("party", party, "party_kind")
        if kind and _instant(kind.collected_at) <= decided.value and kind.value in {"individual", "legal_entity"}:
            case["borrower_type"] = "individual" if kind.value == "individual" else "legal_entity"
            proof("borrower_type", kind, _instant(kind.collected_at))
        if case.get("borrower_type") == "individual":
            citizenship = get("party", party, "citizenship_status")
            choices = {
                "us_citizen": "us_citizen",
                "permanent_resident": "permanent_resident",
            }
            if citizenship and _instant(citizenship.collected_at) <= decided.value and citizenship.value in choices:
                case["citizenship_status"] = choices[citizenship.value]
                proof("citizenship_status", citizenship, _instant(citizenship.collected_at))
        for field in ("owns_agricultural_land", "produces_agricultural_products"):
            fact = get("party", party, field)
            if fact and _instant(fact.collected_at) <= decided.value and fact.value in ("Y", "N"):
                case[field] = fact.value == "Y"
                proof(field, fact, _instant(fact.collected_at))
        return {"domain": "elig", "state": "ready", "case": case}, evidence
    except (KeyError, TypeError, ValueError):
        return None

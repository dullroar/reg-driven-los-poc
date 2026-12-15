"""Map document-backed YBS ownership for one entity at original loan making."""

from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.errors import FactError
from los.review.snapshot import _instant, _ref
from los.services.facts import _escrow_document
from los.services.ybs_owners import ATTRIBUTE, FLAGS, inventory_sources
from los.workflow.events import events_of


def _percent(ratio):
    sign, digits, exponent = ratio.as_tuple()
    return Decimal((sign, digits, exponent + 2))


def owner_case(rt, application, request, request_ref, now, secret):
    """Return an entity supplement only for the same dated inventory and booked request."""
    try:
        fact = rt.store.get("credit_request", request, ATTRIBUTE)
        if fact is None or fact.source != "document" or fact.verification_status != "stated":
            return None
        value = fact.value
        subject = value["subject_id"]
        doc = fact.supporting_document_id
        observed = _instant(value["observed_at"])
        recorded = _instant(fact.collected_at)
        if value["application_id"] != application or not observed <= recorded <= now:
            return None
        loans = rt.conn.execute("SELECT id FROM loan WHERE credit_request_id = ?", (request,)).fetchall()
        if len(loans) != 1:
            return None
        origin = rt.store.get("loan", loans[0]["id"], "consummated_at")
        closes = [event for event in events_of(rt, application, "EV-16") if event.recorded_at <= now]
        if (
            origin is None
            or not isinstance(origin.value, datetime)
            or origin.value.utcoffset() is None
            or not recorded <= origin.value <= now
            or _instant(origin.collected_at) > now
            or len(closes) != 1
            or closes[0].occurred_at != origin.value
        ):
            return None
        if (
            _escrow_document(rt, application, doc, observed) != value["document"]
            or _escrow_document(rt, application, doc, origin.value) != value["document"]
        ):
            return None
        loan_day = origin.value.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
        reads, owners = inventory_sources(rt, application, subject, value["owner_ids"], observed, loan_day=loan_day)
        if {key: item.fact_id for key, item in reads.items()} != value["source_versions"]:
            return None
        return _build_case(rt, application, subject, fact, owners, reads, origin, observed, request_ref, now, secret)
    except (ArithmeticError, FactError, KeyError, StopIteration, TypeError, ValueError):
        return None


def _build_case(rt, application, subject, fact, owners, reads, origin, observed, request_ref, now, secret):
    zone = ZoneInfo(INSTITUTION_ZONE)
    refs = {identity: _ref(secret, "subject", identity) for identity in (subject, *owners)}
    subject_ref = refs[subject]
    case = {
        "evaluation_date": now.astimezone(zone).date().isoformat(),
        "loan_origination_date": origin.value.astimezone(zone).date().isoformat(),
        "primary_obligor_ids": [subject_ref],
        "subjects": [{"id": subject_ref, "type": "entity", "entity_kind": "organization"}],
    }
    evidence = []

    def proof(path, ref, item, *, unit="none", attested=False, effective=None):
        source = str(item.fact_id) if item is not None else now.isoformat()
        recorded = item.collected_at if item is not None else now.isoformat()
        evidence.append(
            {
                "domain": "ybs",
                "field": path,
                "subject_ref": ref,
                "request_ref": request_ref,
                "source_type": "attestation" if attested else "record" if item else "derived",
                "source_ref": _ref(secret, "fact", source),
                "source_version": _ref(secret, "fact-version", source),
                "effective_at": effective.isoformat() if effective is not None else recorded,
                "recorded_at": recorded,
                "event": "review" if item is None else "other",
                "purpose": "other",
                "meaning": "other",
                "unit": unit,
            }
        )

    links = rt.conn.execute(
        "SELECT id FROM application_party WHERE application_id = ? AND party_id = ?", (application, subject)
    ).fetchall()
    if len(links) != 1:
        return None
    link = links[0]["id"]
    kind = reads[f"party:{subject}:party_kind"]
    proof("/evaluation_date", request_ref, None, unit="date")
    proof("/loan_origination_date", subject_ref, origin, unit="date", effective=origin.value)
    proof("/primary_obligor_ids/0", subject_ref, reads[f"application_party:{link}:signs_note"])
    for field in ("id", "type"):
        proof(f"/subjects/0/{field}", subject_ref, kind)
    proof("/subjects/0/entity_kind", subject_ref, reads[f"party:{subject}:entity_type"])
    scope = "/supplement/entities/0"
    attested = {"subject_ref": subject_ref, **{flag: fact.value[flag] for flag in FLAGS}}
    for field in attested:
        proof(f"{scope}/{field}", subject_ref, fact, attested=True, effective=observed)

    reviewed_owners = []
    for index, identity in enumerate(sorted(owners)):
        ref = refs[identity]
        relation, votes, ownership, producer = owners[identity]
        case["subjects"].append({"id": ref, "type": "person", "is_agricultural_producer": producer})
        kind = reads[f"party:{identity}:party_kind"]
        activity = reads[f"party:{identity}:produces_agricultural_products"]
        proof(f"/subjects/{index + 1}/id", ref, kind)
        proof(f"/subjects/{index + 1}/type", ref, kind)
        proof(f"/subjects/{index + 1}/is_agricultural_producer", ref, activity)
        reviewed_owners.append(
            {
                "subject_ref": ref,
                "votes": _percent(votes),
                "beneficial_ownership": _percent(ownership),
                "active_producer": producer,
            }
        )
        path = f"{scope}/owners/{index}"
        proof(f"{path}/subject_ref", ref, kind)
        proof(f"{path}/votes", ref, reads[f"party_relationship:{relation}:voting_pct"], unit="percent")
        proof(
            f"{path}/beneficial_ownership", ref, reads[f"party_relationship:{relation}:ownership_pct"], unit="percent"
        )
        proof(f"{path}/active_producer", ref, activity)

    supplement = {"entities": [{**attested, "owners": reviewed_owners}]}
    return {"domain": "ybs", "state": "ready", "case": case, "supplement": supplement}, evidence

"""Map document-backed YBS ownership for one entity at original loan making."""

from decimal import Decimal
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.review.snapshot import _ref
from los.services.ybs_owners import FLAGS, verified_owner_inventory


def _percent(ratio):
    sign, digits, exponent = ratio.as_tuple()
    return Decimal((sign, digits, exponent + 2))


def owner_case(rt, application, request, request_ref, now, secret):
    """Return an entity supplement only for the same dated inventory and booked request."""
    verified = verified_owner_inventory(rt, application, request, now)
    if verified is None:
        return None
    subject, fact, owners, reads, origin, observed = verified
    return _build_case(rt, application, subject, fact, owners, reads, origin, observed, request_ref, now, secret)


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

"""Record source versions for the bounded YBS direct-owner inventory."""

import json
from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.errors import FactError

ATTRIBUTE = "ybs_owner_inventory_evidence"
FLAGS = ("complete", "ambiguous_control", "overlap", "mixed_structure")
BORROWER_ROLES = {"applicant", "co_applicant", "borrower", "co_borrower"}


def _at(rt, entity, identity, attribute, when):
    from los.services.facts import _escrow_instant

    fact = rt.store.get(entity, identity, attribute)
    day = when.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
    if (
        fact is None
        or _escrow_instant(fact.collected_at) > when
        or (fact.as_of_date is not None and date.fromisoformat(fact.as_of_date) > day)
    ):
        raise FactError("The owner inventory needs current, dated source facts.")
    return fact


def inventory_sources(rt, application, subject, owners, when, *, loan_day=None):
    """Read a single entity obligor and the complete set of recorded direct owners."""
    reads = {}
    day = when.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
    loan_day = loan_day or day

    def get(entity, identity, attribute, *, optional=False):
        if optional and rt.store.get(entity, identity, attribute) is None:
            return None
        fact = _at(rt, entity, identity, attribute, when)
        reads[f"{entity}:{identity}:{attribute}"] = fact
        return fact.value

    links = rt.conn.execute(
        "SELECT id, party_id FROM application_party WHERE application_id = ? ORDER BY rowid", (application,)
    )
    primary = []
    for link in links:
        link_id = link["id"]
        role = get("application_party", link_id, "role")
        if role not in BORROWER_ROLES:
            continue
        liability = get("application_party", link_id, "liability")
        signed = get("application_party", link_id, "signs_note")
        if liability == "primary" and signed is True:
            primary.append(link["party_id"])
    if primary != [subject] or get("party", subject, "party_kind") != "legal_entity":
        raise FactError("The owner inventory needs one primary entity obligor.")
    if get("party", subject, "entity_type") not in {"llc", "corporation"}:
        raise FactError("This owner inventory requires a direct LLC or corporate structure.")

    recorded = {}
    links = rt.conn.execute(
        "SELECT id, from_party_id FROM party_relationship WHERE to_party_id = ? ORDER BY rowid", (subject,)
    )
    for link in links:
        link_id, owner = link["id"], link["from_party_id"]
        if get("party_relationship", link_id, "relationship_type") != "owns":
            continue
        start = get("party_relationship", link_id, "effective_from", optional=True)
        end = get("party_relationship", link_id, "effective_to", optional=True)
        if (start is not None and type(start) is not date) or (end is not None and type(end) is not date):
            raise FactError("The direct owner record needs exact effective dates.")
        active_on_observation = (start is None or start <= day) and (end is None or day <= end)
        active_on_origination = (start is None or start <= loan_day) and (end is None or loan_day <= end)
        if active_on_observation != active_on_origination:
            raise FactError("The ownership changed before the loan was made.")
        if not active_on_observation:
            continue
        if owner in recorded or owner == subject or get("party", owner, "party_kind") != "individual":
            raise FactError("The direct owner record is ambiguous or needs specialist review.")
        voting = get("party_relationship", link_id, "voting_pct")
        ownership = get("party_relationship", link_id, "ownership_pct")
        producer = get("party", owner, "produces_agricultural_products")
        if not all(
            isinstance(v, Decimal) and v.is_finite() and 0 <= v <= 1 for v in (voting, ownership)
        ) or producer not in {"Y", "N"}:
            raise FactError("Each recorded owner needs vote and ownership shares and producer evidence.")
        recorded[owner] = (link_id, voting, ownership, producer == "Y")
    if set(recorded) != set(owners):
        raise FactError("The submitted owner list must match the recorded direct owners.")
    return reads, recorded


def prepare_inventory(rt, request, value, *, by, source, as_of_date, verification_status, document_id):
    """Accept a document-backed staff assertion, with exact current owner facts."""
    from los.services.facts import _escrow_document, _escrow_instant

    required = {"subject_id", "owner_ids", "observed_at", *FLAGS}
    if not isinstance(value, dict) or set(value) != required:
        raise FactError("Give the complete owner inventory observation.")
    owners = value["owner_ids"]
    if (
        not isinstance(value["subject_id"], str)
        or not isinstance(owners, list)
        or not 1 <= len(owners) <= 99
        or any(not isinstance(owner, str) or not owner for owner in owners)
        or len(set(owners)) != len(owners)
        or any(type(value[flag]) is not bool for flag in FLAGS)
        or source != "document"
        or verification_status != "stated"
        or not document_id
    ):
        raise FactError("Give unique direct owners, recorded findings and the source document.")
    user = rt.conn.execute("SELECT roles FROM app_user WHERE user_id = ?", (by,)).fetchone()
    if not user or not {"underwriter", "compliance"}.intersection(json.loads(user["roles"])):
        raise FactError("The user is not authorized to record the owner inventory.")
    scope = rt.conn.execute("SELECT application_id FROM credit_request WHERE id = ?", (request,)).fetchone()
    when = _escrow_instant(value["observed_at"])
    day = when.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
    supplied = as_of_date.isoformat() if type(as_of_date) is date else as_of_date
    if scope is None or when > rt.clock.now() or supplied != day.isoformat():
        raise FactError("The application scope, observation time and as-of date must agree.")
    document = _escrow_document(rt, scope["application_id"], document_id, when)
    reads, recorded = inventory_sources(rt, scope["application_id"], value["subject_id"], owners, when)
    for index in (1, 2):
        total = sum(owner[index] for owner in recorded.values())
        if total > 1 or (value["complete"] and total != 1):
            raise FactError("A complete inventory needs exactly all voting and ownership shares.")
    return {
        **value,
        "application_id": scope["application_id"],
        "owner_ids": sorted(owners),
        "observed_at": when.isoformat(),
        "document": document,
        "source_versions": {key: fact.fact_id for key, fact in reads.items()},
    }


def verified_owner_inventory(rt, application, request, now):
    """Verify the dated document, booked event and current inventory sources."""
    from los.review.snapshot import _instant
    from los.services.facts import _escrow_document
    from los.workflow.events import events_of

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
        return subject, fact, owners, reads, origin, observed
    except (ArithmeticError, FactError, KeyError, StopIteration, TypeError, ValueError):
        return None

"""Document a qualified review of a disputed private flood policy."""

import json
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.db.connection import transaction
from los.errors import FactError
from los.rules.base import RuleContext
from los.rules.sources import DatabaseSource
from los.services.facts import _escrow_document
from los.workflow.events import events_of, record_event, register_event_type

EVENT = "flood_policy_dispute_review_recorded"
register_event_type(EVENT, "Qualified flood policy dispute review")
FIELDS = (
    "policy_kind",
    "private_policy_basis",
    "building_coverage",
    "building_allocations",
    "effective_date",
    "expiry_date",
    "coverage_type",
    "contents_coverage",
    "flood_contents_building_id",
    "carrier",
    "policy_number",
    "flood_private_acceptance",
)


def _scope(rt, app, request, policy):
    row = rt.conn.execute(
        "SELECT 1 FROM insurance_policy p JOIN collateral_link l ON l.collateral_id=p.collateral_id "
        "JOIN credit_request r ON r.id=l.credit_request_id "
        "WHERE r.application_id=? AND r.id=? AND p.id=?",
        (app, request, policy),
    ).fetchone()
    if row is None:
        return None
    versions = {
        name: fact.fact_id if (fact := rt.store.get("insurance_policy", policy, name)) else None for name in FIELDS
    }
    kind = rt.store.get("insurance_policy", policy, "policy_kind")
    basis = rt.store.get("insurance_policy", policy, "private_policy_basis")
    if (
        kind is None
        or kind.value != "private"
        or basis is None
        or basis.value not in {"mutual_aid", "discretionary_acceptance"}
    ):
        return None
    return {"request_id": request, "policy_id": policy, "basis": basis.value, "fact_versions": versions}


def _active_policy(rt, day):
    ctx = RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), day)
    selected = ctx.policy_adoption(
        "lender.d12.disputed_policy_review", unit="none", selector="event_date", value_type="text"
    )
    return (
        ctx.binding_status() == "matched"
        and selected.status == "active"
        and selected.bundle_id == ctx.matched_release()
        and selected.selected is not None
        and selected.selected.value == "qualified reviewer for disputed private or mutual aid policy"
    )


def record(rt, app, request, policy, document_id, qualification, dispute, decision, *, by):
    with transaction(rt.conn):
        scope = _scope(rt, app, request, policy)
        if scope is None or not _active_policy(rt, rt.clock.today()):
            raise FactError("Select a current private or mutual-aid policy and dated review policy.")
        if not all(isinstance(x, str) and x.strip() for x in (qualification, dispute, decision)):
            raise FactError("Record the reviewer's qualification, the dispute and the review decision.")
        if decision not in {"accepted", "not_accepted", "review"}:
            raise FactError("Select an accepted, not accepted, or review decision.")
        document = _escrow_document(rt, app, document_id, rt.clock.now())
        payload = {
            "scope": scope,
            "document": document,
            "qualification": qualification.strip(),
            "dispute": dispute.strip(),
            "decision": decision.strip(),
        }
        return record_event(rt, app, EVENT, by=by, evidence=[document_id], payload=payload)


def valid(rt, app, request, policy):
    scope = _scope(rt, app, request, policy)
    if scope is None:
        return False
    for event in reversed(events_of(rt, app, EVENT)):
        p = event.payload
        if p.get("scope") != scope:
            continue
        try:
            user = rt.conn.execute("SELECT roles FROM app_user WHERE user_id=?", (event.recorded_by,)).fetchone()
            return not (
                p.get("scope") != scope
                or p.get("decision") != "accepted"
                or not user
                or "compliance" not in json.loads(user["roles"])
                or event.recorded_at > rt.clock.now()
                or not _active_policy(rt, event.recorded_at.astimezone(ZoneInfo(INSTITUTION_ZONE)).date())
                or event.evidence_document_ids != (p["document"]["document_id"],)
                or not all(isinstance(p.get(k), str) and p[k].strip() for k in ("qualification", "dispute", "decision"))
                or _escrow_document(rt, app, p["document"]["document_id"], event.recorded_at) != p["document"]
            )
        except (FactError, KeyError, TypeError, ValueError):
            return False
    return False

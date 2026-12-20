"""Intake operations: applications, parties, credit requests, collateral, pricing and the acts that move an
application to underwriting.

Specification Part II sections 2, 3.1 to 3.7 and 6.1. An operation here reads the call and calls one service
function. It holds no rule and no threshold. A read model (a SELECT that joins tables) has the comment
`# read model`.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from contextlib import nullcontext
from typing import Any

from los.db.connection import transaction
from los.db.schema import parent_table
from los.deadlines.engine import deadlines_of, load_rules
from los.errors import FactError
from los.flood_facts import validate_flood_fact
from los.operations.registry import BadRequest, Call, NotFound, operation
from los.rules.engine import initial_structure_facts, run_rules
from los.services import intake, organizations
from los.services import pricing as pricing_service
from los.services.facts import application_of, create_row, record_facts
from los.types import decode, new_id
from los.workflow.events import events_of
from los.workflow.states import allowed_next, is_terminal, status_of
from los.workflow.tasks import tasks_of

# Child entities that have an operation of their own: `add_child` must not go around their checks.
_OWN_OPERATION = frozenset(
    {
        "credit_request",
        "originating_office",
        "credit_enhancement",
        "credit_risk_assessment",
        "hvcre_reclassification",
        "mortgage_originator_involvement",
        "purpose_allocation",
        "pricing_terms",
        "valuation",
        "credit_decision",
        "loan",
        "disbursement",
        "fee",
    }
)
_PRICING_RESULTS = ("apr", "apor", "apor_table_date", "apor_term_used", "rate_spread", "eir")


# ------------------------------------------------------------------------------------------------ helpers


def _office_name(call: Call, facts: dict) -> str | None:
    """Show inconsistent office evidence as needing review."""
    institution = facts.get("originating_institution_id")
    office = facts.get("originating_office_id")
    if not institution and not office:
        return None
    if not organizations.valid_pair(call.rt, institution, office):
        return "Needs review"
    return call.rt.store.get("originating_office", office, "name").value


_ADDRESS = re.compile(
    r"^(?P<line1>[^,]+?)\s*,\s*(?P<city>[^,]+?)\s*,\s*(?P<state>[A-Z]{2})\s+(?P<postal_code>\d{5}(-\d{4})?)$"
)


def _one_line_address(text: str) -> dict[str, str]:
    """An address as a person writes it: street, city, then the state and the postal code."""
    found = _ADDRESS.match(text.strip())
    if not found:
        raise FactError("Enter the address as street, city, state and postal code: 12 Main St, Ames, IA 50010.")
    return found.groupdict()


def decode_values(call: Call, entity: str, values: Mapping[str, Any], *, text_only: bool = False) -> dict[str, Any]:
    """Decode a map of attribute to text with the types of the catalog. A bad value raises `FactError`.

    An empty text is left out. A value that is already a `bool` or an `int` stays as it is.
    """
    decoded: dict[str, Any] = {}
    for attribute, text in values.items():
        where = f"{entity}.{attribute}"
        if entity == "credit_request" and attribute == "dti_evidence":
            raise FactError("Use underwriting.record_dti for DTI evidence.", field=where)
        if entity == "credit_request" and attribute in {"atr_evidence", "atr_scope_evidence"}:
            raise FactError("Use the ability-to-repay evidence operation.", field=where)
        if entity == "credit_request" and attribute in {
            "respa_lender_basis",
            "respa_property_basis",
            "respa_transaction_basis",
        }:
            raise FactError("Use respa.record_evidence for documentary evidence.", field=where)
        if entity == "credit_request" and attribute in {
            "mla_transaction_evidence",
            "mla_consumer_checks",
            "mla_mapr_evidence",
            "mla_terms_evidence",
            "mla_disclosure_evidence",
        }:
            raise FactError("Use the dedicated military lending evidence operation.", field=where)
        try:
            attr = call.rt.catalog.attribute(entity, attribute)
        except KeyError:
            raise FactError(f"The attribute '{where}' does not exist.", field=where) from None
        if attr.obligation_class == "D":
            raise FactError(
                f"{where} is derived by a rule. It can not be recorded here.", field=where, spec_ids=("F-3",)
            )
        if not text_only and (
            (type(text) is bool and attr.type == "Bool") or (type(text) is int and attr.type in ("Int", "Year"))
        ):
            decoded[attribute] = text
            continue
        if not isinstance(text, str):
            raise FactError(f"{where}: send the value as text.", field=where)
        if text.strip() == "":
            continue
        if _changes_assignment(call, entity, attribute, text):
            raise FactError(f"{where}: use the operation applications.assign to set this user.", field=where)
        try:
            if (entity, attribute) == ("credit_request", "outstanding_principal_balance"):
                validate_flood_fact(call.rt.conn, entity, "", attribute, text)
            if text == "Unknown" and attr.type not in ("Tri", "Text"):
                raise FactError(f"{attr.type} does not accept Unknown.")
            if attribute == "address" and attr.type == "Record" and not text.lstrip().startswith("{"):
                decoded[attribute] = _one_line_address(text)
            else:
                decoded[attribute] = decode(text, attr.type)
        except FactError as error:
            raise FactError(f"{where}: {error.message}", field=where) from None
    return decoded


def _changes_assignment(call: Call, entity: str, attribute: str, text: str) -> bool:
    """True when a generic fact write would change an assigned user. Only `applications.assign` may do that.

    A form sends each current value again, so a value that does not change is not a change.
    """
    if entity != "application" or attribute not in intake.ASSIGNMENT_ROLES:
        return False
    return text != current_values(call, entity, call.path.get("entity_id", "")).get(attribute)


def current_values(call: Call, entity: str, entity_id: str) -> dict[str, Any]:
    """The current value of each fact of one entity row, by attribute."""
    return {name: fact.value for name, fact in call.rt.store.current(entity, entity_id).items()}


def _current_pricing(call: Call, request_id: str, terms_id: str) -> dict[str, Any]:
    values = current_values(call, "pricing_terms", terms_id)
    assessment = pricing_service.assess_current_eir(call.rt, request_id)
    if assessment.group.status != "not_grouped":
        if assessment.terms_id and assessment.terms_id != terms_id:
            values = current_values(call, "pricing_terms", assessment.terms_id)
            values["pricing_terms_id"] = assessment.terms_id
        values["eir"] = assessment.eir
        values["eir_status"] = assessment.status
        if assessment.reason:
            values["eir_review_reason"] = assessment.reason
    return values


def _application(call: Call) -> str:
    application_id = call.path["application_id"]
    row = call.rt.conn.execute("SELECT 1 FROM application WHERE id = ?", (application_id,)).fetchone()  # read model
    if row is None:
        raise NotFound(f"there is no application {application_id}")
    return application_id


def _request_row(call: Call) -> str:
    credit_request_id = call.path["credit_request_id"]
    row = call.rt.conn.execute(
        "SELECT 1 FROM credit_request WHERE id = ?", (credit_request_id,)
    ).fetchone()  # read model
    if row is None:
        raise NotFound(f"there is no credit request {credit_request_id}")
    return credit_request_id


def _status_result(call: Call, application_id: str) -> dict[str, Any]:
    return {"ok": True, "application_id": application_id, "status": status_of(call.rt, application_id)}


def _provenance(body: Mapping[str, Any]) -> dict[str, Any]:
    return {key: body[key] for key in ("as_of_date", "verification_status", "supporting_document_id") if key in body}


# ------------------------------------------------------------------------------------------------ list, get


@operation("applications.list", "GET", "/applications", summary="List the applications with status and next deadline")
def list_applications(call: Call) -> dict:
    """Result: `{"items": [{"application_id", "application_number", "status", "channel", "received_at",
    "principal_applicant" (legal name or null), "requested_amount" (text, the sum of the credit requests, or
    null), "next_deadline": {"due_at", "deadline_rule_id", "title" (the name of the deadline)} or null,
    "open_tasks" (count), "assigned_officer_user_id", "assigned_officer_name",
    "assigned_csr_user_id", "assigned_csr_name" (each null when no user is set)}]}`, sorted by `application_id`.
    Query, each one optional: `status` keeps the applications with that status. `assigned_to` (a user ID, or `me`)
    keeps the applications where that user is the loan officer or the representative. `open` = `true` keeps the
    applications with no final status; `false` keeps all. 400 for another value of `open`. `number` keeps the
    application with that whole application number, with no case. `q` keeps the applications whose application
    number or principal applicant name holds that text, with no case."""
    rt = call.rt
    wanted = call.query.get("status")
    number = call.query.get("number", "").strip().upper()
    assigned_to = call.query.get("assigned_to")
    if assigned_to == "me":
        assigned_to = call.user["user_id"]
    needle = call.query.get("q", "").strip().casefold()
    open_text = call.query.get("open", "")
    if open_text not in ("", "true", "false"):
        raise BadRequest("open must be true or false", {"open": "send true or false"})
    names = dict(rt.conn.execute("SELECT user_id, display_name FROM app_user").fetchall())  # read model
    rules = load_rules(rt.reference_dir)
    waiting = {rule.spec_id for rule in rules if rule.method == "not_before"}
    titles = {rule.spec_id: rule.title for rule in rules}
    items = []
    for row in rt.conn.execute("SELECT id FROM application ORDER BY rowid").fetchall():  # read model
        application_id = row[0]
        status = status_of(rt, application_id)
        if (wanted and status != wanted) or (open_text == "true" and is_terminal(status)):
            continue
        facts = current_values(call, "application", application_id)
        if number and facts.get(intake.NUMBER) != number:
            continue
        officer, csr = (facts.get(name) for name in intake.ASSIGNMENT_ROLES)
        if assigned_to and assigned_to not in (officer, csr):
            continue
        party_id = facts.get("notice_recipient_party_id")
        if not party_id:
            for link in rt.conn.execute(  # read model
                "SELECT id, party_id FROM application_party WHERE application_id = ? ORDER BY rowid", (application_id,)
            ):
                if current_values(call, "application_party", link["id"]).get("role") in ("borrower", "applicant"):
                    party_id = link["party_id"]
                    break
        principal = current_values(call, "party", party_id).get("legal_name") if party_id else None
        if needle and not any(needle in str(text).casefold() for text in (facts.get(intake.NUMBER), principal) if text):
            continue
        amounts = [
            current_values(call, "credit_request", r[0]).get("requested_amount")
            for r in rt.conn.execute("SELECT id FROM credit_request WHERE application_id = ?", (application_id,))
        ]
        amounts = [a for a in amounts if a is not None]
        deadline = min(
            (
                d
                for d in deadlines_of(rt, application_id, "open")
                if d.cls == "M" and d.due_at and d.deadline_rule_id not in waiting
            ),
            key=lambda d: (d.due_at, d.deadline_id),
            default=None,
        )
        items.append(
            {
                "application_id": application_id,
                "application_number": facts.get(intake.NUMBER),
                "status": status,
                "channel": facts.get("channel"),
                "received_at": facts.get("received_at"),
                "principal_applicant": principal,
                "requested_amount": sum(amounts) if amounts else None,
                "next_deadline": {
                    "due_at": deadline.due_at,
                    "deadline_rule_id": deadline.deadline_rule_id,
                    "title": titles.get(deadline.deadline_rule_id, ""),
                }
                if deadline
                else None,
                "open_tasks": len(tasks_of(rt, application_id)),
                "originating_office_id": facts.get("originating_office_id"),
                "originating_office_name": _office_name(call, facts),
                "assigned_officer_user_id": officer,
                "assigned_officer_name": names.get(officer),
                "assigned_csr_user_id": csr,
                "assigned_csr_name": names.get(csr),
            }
        )
    return {"items": items}


def _missing_items(rt, application_id: str) -> list[str]:
    """The items that `intake.mark_incomplete` put in the reason of the status."""
    reasons = [
        event.payload.get("reason", "")
        for event in events_of(rt, application_id, "state_changed")
        if event.payload.get("to") == "incomplete"
    ]
    reason = reasons[-1] if reasons else ""
    prefix = "Missing items: "
    return reason.removeprefix(prefix).split("; ") if reason.startswith(prefix) else []


def _party_order(party: dict) -> tuple[int, str, str]:
    """A fixed order: the applicants first, an evaluator last, then the name. The IDs are random."""
    role = party.get("role")
    rank = 0 if role in ("borrower", "applicant") else 2 if role == "evaluator" else 1
    return (rank, str(party.get("legal_name") or "").casefold(), party["application_party_id"])


@operation("applications.get", "GET", "/applications/{application_id}", summary="Get the overview of one application")
def get_application(call: Call) -> dict:
    """Result: `{"application_id", "application_number", "status", "channel", "received_at",
    "allowed_transitions": [status], "is_final": bool (true when the status is final),
    "missing_items": [text] (the items of an `incomplete` application, else empty),
    "parties": [{"application_party_id", "party_id", "legal_name", "party_kind", "role", "liability",
    "signs_note"}], "credit_requests": [{"credit_request_id", <the facts of the request>, "purposes":
    [{"purpose_allocation_id", "use_of_proceeds", "amount", "purpose_class"}], "collateral": [{"collateral_id",
    "collateral_link_id", "lien_position", <the facts of the collateral>}], "pricing": {"pricing_terms_id",
    <the facts of the pricing terms>} or null}], "open_tasks": [{"task_id", "kind", "title", "spec_id", "ref",
    "due_at", "created_at"}]}`. Money is text. 404 for an unknown application. `allowed_transitions` is sorted
    and comes from the state diagram."""
    rt = call.rt
    application_id = _application(call)
    status = status_of(rt, application_id)
    facts = current_values(call, "application", application_id)
    parties = []
    for link in rt.conn.execute(  # read model
        "SELECT id, party_id FROM application_party WHERE application_id = ? ORDER BY rowid", (application_id,)
    ).fetchall():
        party = current_values(call, "party", link["party_id"])
        parties.append(
            {
                "application_party_id": link["id"],
                "party_id": link["party_id"],
                "legal_name": party.get("legal_name"),
                "party_kind": party.get("party_kind"),
                **current_values(call, "application_party", link["id"]),
            }
        )
    parties.sort(key=_party_order)
    requests = []
    for row in rt.conn.execute(
        "SELECT id FROM credit_request WHERE application_id = ? ORDER BY rowid", (application_id,)
    ):
        request_id = row[0]
        purposes = [
            {"purpose_allocation_id": r[0], **current_values(call, "purpose_allocation", r[0])}
            for r in rt.conn.execute(
                "SELECT id FROM purpose_allocation WHERE credit_request_id = ? ORDER BY rowid", (request_id,)
            )
        ]
        collateral = [
            {
                "collateral_id": r["collateral_id"],
                "collateral_link_id": r["id"],
                **current_values(call, "collateral_link", r["id"]),
                **current_values(call, "collateral", r["collateral_id"]),
            }
            for r in rt.conn.execute(
                "SELECT id, collateral_id FROM collateral_link WHERE credit_request_id = ? ORDER BY rowid",
                (request_id,),
            )
        ]
        terms = rt.conn.execute("SELECT id FROM pricing_terms WHERE credit_request_id = ?", (request_id,)).fetchone()
        requests.append(
            {
                "credit_request_id": request_id,
                **current_values(call, "credit_request", request_id),
                "purposes": purposes,
                "collateral": collateral,
                "pricing": {"pricing_terms_id": terms[0], **_current_pricing(call, request_id, terms[0])}
                if terms
                else None,
            }
        )
    open_tasks = [
        {
            "task_id": task.task_id,
            "kind": task.kind,
            "title": task.title,
            "spec_id": task.spec_id,
            "ref": task.ref,
            "due_at": task.due_at,
            "created_at": task.created_at,
        }
        for task in tasks_of(rt, application_id)
    ]
    return {
        "application_id": application_id,
        "application_number": facts.get(intake.NUMBER),
        "notice_recipient_party_id": facts.get("notice_recipient_party_id"),
        "originating_institution_id": facts.get("originating_institution_id"),
        "originating_office_id": facts.get("originating_office_id"),
        "originating_office_name": _office_name(call, facts),
        "status": status,
        "channel": facts.get("channel"),
        "received_at": facts.get("received_at"),
        "allowed_transitions": sorted(allowed_next(status)),
        "is_final": is_terminal(status),
        "missing_items": _missing_items(rt, application_id) if status == "incomplete" else [],
        "parties": parties,
        "credit_requests": requests,
        "open_tasks": open_tasks,
    }


@operation(
    "applications.recorded_items",
    "GET",
    "/applications/{application_id}/recorded-items",
    summary="List recorded items of an application",
)
def recorded_items(call: Call) -> dict:
    """Return fees, documents, verification requests, insurance policies and booked loans."""
    app = _application(call)
    rt = call.rt

    def fields(entity: str, entity_id: str, names: tuple[str, ...]) -> dict:
        values = current_values(call, entity, entity_id)
        return {key: values.get(key) for key in names}

    def rows(entity: str, sql: str, names: tuple[str, ...]) -> list[dict]:
        return [fields(entity, row[0], names) for row in rt.conn.execute(sql, (app,))]

    fees = rows(
        "fee",
        "SELECT f.id FROM fee f JOIN credit_request c ON c.id=f.credit_request_id WHERE c.application_id=?",
        ("fee_type", "amount"),
    )
    policies = rows(
        "insurance_policy",
        "SELECT DISTINCT p.id FROM insurance_policy p JOIN collateral_link l ON l.collateral_id=p.collateral_id "
        "JOIN credit_request c ON c.id=l.credit_request_id WHERE c.application_id=?",
        ("carrier", "policy_number", "building_coverage"),
    )
    loans = rows(
        "loan",
        "SELECT l.id FROM loan l JOIN credit_request c ON c.id=l.credit_request_id WHERE c.application_id=?",
        ("accounting_classification", "call_report_category", "cecl_segment"),
    )
    documents = [
        fields("document", e.payload["document_id"], ("document_type", "source"))
        for e in events_of(rt, app, "application_document_recorded")
    ]
    requests = [e.payload for e in events_of(rt, app, "verification_documents_requested")]
    return {
        "fees": fees,
        "policies": policies,
        "loans": loans,
        "documents": documents,
        "verification_requests": requests,
    }


@operation(
    "applications.party_contacts",
    "GET",
    "/applications/{application_id}/party-contacts",
    summary="Read party contact data",
    roles=("customer_service_rep", "examiner"),
)
def party_contacts(call: Call) -> dict:
    """Return the contact points and addresses of parties on the application."""
    app = _application(call)
    rt = call.rt
    parties = []
    for row in rt.conn.execute("SELECT DISTINCT party_id FROM application_party WHERE application_id = ?", (app,)):
        party_id = row[0]
        facts = current_values(call, "party", party_id)
        addresses = [
            current_values(call, "address", a[0])
            for a in rt.conn.execute("SELECT id FROM address WHERE party_id = ?", (party_id,))
        ]
        parties.append({"party_id": party_id, "contact_points": facts.get("contact_points"), "addresses": addresses})
    return {"parties": parties}


# ------------------------------------------------------------------------------------------------ commands


@operation(
    "applications.create",
    "POST",
    "/applications",
    summary="Take a new application",
    roles=("loan_officer", "customer_service_rep"),
    body={"channel": "Code", "received_at": "Timestamp?"},
)
def create_application(call: Call) -> dict:
    """Result: `{"ok": true, "application_id", "status"}`. The status is `received`. 422 `invalid_fact` for a
    channel or a time that the catalog refuses."""
    body = call.body
    application_id = intake.create_application(
        call.rt, by=call.user["user_id"], channel=body["channel"], received_at=body.get("received_at")
    )
    return _status_result(call, application_id)


@operation(
    "applications.assign",
    "POST",
    "/applications/{application_id}/assignment",
    summary="Set the loan officer and the representative of an application",
    roles=("loan_officer", "customer_service_rep", "compliance"),
    body={"assigned_officer_user_id": "Text?", "assigned_csr_user_id": "Text?", "change_reason": "Text?"},
)
def assign(call: Call) -> dict:
    """Result: `{"ok": true, "application_id", "assigned_officer_user_id", "assigned_csr_user_id"}` (each user is
    null when it is not set). Send one user or the two. 400 when none is sent. 422 `invalid_fact` (nothing written)
    for a user who does not have the right role, or for a change of a user with no `change_reason`. 404 for an
    unknown application."""
    application_id = _application(call)
    users = {name: call.body[name] for name in intake.ASSIGNMENT_ROLES if name in call.body}
    if not users:
        raise BadRequest("send assigned_officer_user_id, assigned_csr_user_id, or the two")
    intake.assign(call.rt, application_id, users, by=call.user["user_id"], change_reason=call.body.get("change_reason"))
    facts = current_values(call, "application", application_id)
    return {"ok": True, "application_id": application_id, **{n: facts.get(n) for n in intake.ASSIGNMENT_ROLES}}


@operation(
    "applications.add_party",
    "POST",
    "/applications/{application_id}/parties",
    summary="Put a party on an application",
    roles=("loan_officer", "customer_service_rep"),
    body={
        "party_id": "Id?",
        "party": "Object?",
        "role": "Code",
        "liability": "Code",
        "signs_note": "Bool",
        "source": "Code?",
    },
)
def add_party(call: Call) -> dict:
    """Result: `{"ok": true, "party_id", "application_party_id"}`. Send `party_id` (a known party) or `party` (an
    object of attribute to text: the facts of a new party), not both. 400 when neither or both are sent. 422
    `invalid_fact` for an unknown party or a value that the catalog refuses. 404 for an unknown application."""
    application_id = _application(call)
    body = call.body
    if ("party_id" in body) == ("party" in body):
        raise BadRequest("send either party_id or party", {"party_id": "send one of party_id and party"})
    party: Any = body["party_id"] if "party_id" in body else decode_values(call, "party", body["party"])
    source = body.get("source") or intake.STATED
    link = intake.add_party(
        call.rt,
        application_id,
        party,
        body["role"],
        body["liability"],
        body["signs_note"],
        by=call.user["user_id"],
        source=source,
    )
    return {"ok": True, "party_id": link.party_id, "application_party_id": link.link_id}


@operation(
    "applications.add_credit_request",
    "POST",
    "/applications/{application_id}/credit-requests",
    summary="Add a credit request with its purposes",
    roles=("loan_officer", "customer_service_rep"),
    body={"facts": "Object", "purposes": "List", "source": "Code?"},
)
def add_credit_request(call: Call) -> dict:
    """Result: `{"ok": true, "credit_request_id"}`. `facts` has the attributes of `credit_request` as text.
    `purposes` is a list of objects with the attributes of `purpose_allocation` as text. 422 `invalid_fact`
    (nothing written) when the purpose amounts do not add up to `requested_amount`, or for a value that the
    catalog refuses. 404 for an unknown application."""
    application_id = _application(call)
    body = call.body
    facts = decode_values(call, "credit_request", body["facts"])
    purposes = []
    for purpose in body["purposes"]:
        if not isinstance(purpose, dict):
            raise FactError("purposes: each purpose must be an object.")
        purposes.append(decode_values(call, "purpose_allocation", purpose))
    request_id = intake.add_credit_request(
        call.rt,
        application_id,
        facts,
        purposes,
        by=call.user["user_id"],
        source=body.get("source") or intake.STATED,
    )
    return {"ok": True, "credit_request_id": request_id}


@operation(
    "applications.add_collateral",
    "POST",
    "/credit-requests/{credit_request_id}/collateral",
    summary="Add a collateral to a credit request",
    roles=("loan_officer", "customer_service_rep"),
    body={"collateral": "Object", "link": "Object", "source": "Code?"},
)
def add_collateral(call: Call) -> dict:
    """Result: `{"ok": true, "collateral_id", "collateral_link_id"}`. `collateral` has the facts of the property and
    `link` has the facts of the link (for example `lien_position`), both as text. 404 for an unknown credit
    request. 422 `invalid_fact` for a value that the catalog refuses."""
    request_id = _request_row(call)
    body = call.body
    collateral_id, link_id = intake.add_collateral(
        call.rt,
        request_id,
        decode_values(call, "collateral", body["collateral"]),
        decode_values(call, "collateral_link", body["link"]),
        by=call.user["user_id"],
        source=body.get("source") or intake.STATED,
    )
    return {"ok": True, "collateral_id": collateral_id, "collateral_link_id": link_id}


@operation(
    "applications.add_child",
    "POST",
    "/entities/{entity}/{entity_id}/children/{child_entity}",
    summary="Make a child entity row of a parent row with its first facts",
    roles=("loan_officer", "customer_service_rep", "underwriter"),
    body={
        "values": "Object",
        "source": "Code",
        "as_of_date": "Date?",
        "verification_status": "Code?",
        "supporting_document_id": "Id?",
    },
)
def add_child(call: Call) -> dict:
    """Result: `{"ok": true, "entity": <child entity>, "entity_id": <new ID>}`. The child entity must be one that the
    catalog lists for the parent entity, with the parent as its only parent. 404 for an unknown or restricted
    entity or an absent parent row. 400 for a child entity that the parent does not have, or one that has its own
    operation. 422 `invalid_fact` (nothing written) for a value that the catalog refuses."""
    rt = call.rt
    entity, entity_id, child = call.path["entity"], call.path["entity_id"], call.path["child_entity"]
    try:
        parent_definition = rt.catalog.entity(entity)
        child_definition = rt.catalog.entity(child)
    except KeyError as error:
        raise NotFound(f"there is no entity {error.args[0]}") from None
    if parent_definition.restricted or child_definition.restricted:
        raise NotFound("there is no such entity")  # restricted data has no children here
    if rt.conn.execute(f'SELECT 1 FROM "{entity}" WHERE id = ?', (entity_id,)).fetchone() is None:  # read model
        raise NotFound(f"there is no {entity} {entity_id}")
    names = {item.entity for item in rt.catalog.entities()}
    if len(child_definition.parents) != 1 or parent_table(child_definition.parents[0], names) != entity:
        raise BadRequest(f"{child} is not a child entity of {entity}")
    if child in _OWN_OPERATION:
        raise BadRequest(f"{child} has its own operation")
    body = call.body
    values = decode_values(call, child, body["values"])
    by = call.user["user_id"]
    with transaction(rt.conn):
        child_id = create_row(rt, child, by=by, parents={child_definition.parents[0]: entity_id}, entity_id=new_id())
        initial_shape = initial_structure_facts(rt, child_id) if child == "structure" else nullcontext()
        with initial_shape:
            record_facts(rt, child, child_id, values, by=by, source=body["source"], **_provenance(body))

        for application_id in application_of(rt, child, child_id):
            changes = run_rules(rt, application_id, by=by)
            if child == "structure" and not changes:
                from los.deadlines.engine import sync

                sync(rt, application_id)
    return {"ok": True, "entity": child, "entity_id": child_id}


@operation(
    "applications.price",
    "POST",
    "/credit-requests/{credit_request_id}/pricing",
    summary="Store the pricing terms of a credit request",
    roles=("loan_officer",),
    body={"terms": "Object", "change_reason": "Text?"},
)
def price(call: Call) -> dict:
    """Result: `{"ok": true, "pricing_terms_id", "apr", "apor", "apor_table_date", "apor_term_used",
    "rate_spread", "eir"}`. A derived value is text, or null when it does not exist yet. 404 for an unknown
    credit request. 422 `invalid_fact` for a value that the catalog refuses."""
    request_id = _request_row(call)
    body = call.body
    terms_id = pricing_service.price(
        call.rt,
        request_id,
        decode_values(call, "pricing_terms", body["terms"]),
        by=call.user["user_id"],
        change_reason=body.get("change_reason"),
    )
    values = _current_pricing(call, request_id, terms_id)
    return {
        "ok": True,
        "pricing_terms_id": terms_id,
        **{name: values.get(name) for name in _PRICING_RESULTS},
        **{name: values[name] for name in ("loan_calculation_result",) if name in values},
        **{name: values[name] for name in ("eir_status", "eir_review_reason") if name in values},
    }


@operation(
    "applications.intent_to_proceed",
    "POST",
    "/applications/{application_id}/intent-to-proceed",
    summary="Record that the applicant wants to proceed",
    roles=("loan_officer", "customer_service_rep"),
    body={"method": "Code", "who": "Text"},
)
def intent_to_proceed(call: Call) -> dict:
    """Result: `{"ok": true, "application_id", "status"}`. 422 `invalid_fact` when `method` or `who` is empty.
    404 for an unknown application."""
    application_id = _application(call)
    intake.record_intent_to_proceed(
        call.rt, application_id, by=call.user["user_id"], method=call.body["method"], who=call.body["who"]
    )
    return _status_result(call, application_id)


@operation(
    "applications.mark_incomplete",
    "POST",
    "/applications/{application_id}/incomplete",
    summary="Mark an application incomplete and list the missing items",
    roles=("loan_officer", "customer_service_rep"),
    body={"missing_items": "List"},
)
def mark_incomplete(call: Call) -> dict:
    """Result: `{"ok": true, "application_id", "status"}` (status `incomplete`). 409 `workflow` when the diagram
    does not allow it. 422 `invalid_fact` for an empty list. 404 for an unknown application."""
    application_id = _application(call)
    items = [str(item) for item in call.body["missing_items"]]
    intake.mark_incomplete(call.rt, application_id, items, by=call.user["user_id"])
    return _status_result(call, application_id)


@operation(
    "applications.items_supplied",
    "POST",
    "/applications/{application_id}/items-supplied",
    summary="Record that the applicant supplied the missing items",
    roles=("loan_officer", "customer_service_rep"),
    body={"items": "List?"},
)
def items_supplied(call: Call) -> dict:
    """Result: `{"ok": true, "application_id", "status"}` (status `received`). 409 `workflow` when the
    application is not `incomplete`. 404 for an unknown application."""
    application_id = _application(call)
    items = [str(item) for item in call.body.get("items", [])]
    intake.items_supplied(call.rt, application_id, by=call.user["user_id"], items=items)
    return _status_result(call, application_id)


@operation(
    "applications.mark_complete",
    "POST",
    "/applications/{application_id}/complete",
    summary="Mark an application complete and start underwriting",
    roles=("loan_officer",),
    body={},
)
def mark_complete(call: Call) -> dict:
    """Result: `{"ok": true, "application_id", "status"}` (status `underwriting`). 409 `workflow` when the
    application is not `received` or lacks a linked party or credit request. 404 for an unknown application."""
    application_id = _application(call)
    intake.mark_complete(call.rt, application_id, by=call.user["user_id"])
    return _status_result(call, application_id)


@operation(
    "applications.withdraw",
    "POST",
    "/applications/{application_id}/withdraw",
    summary="Record that the applicant withdrew",
    roles=("loan_officer", "customer_service_rep"),
    body={},
)
def withdraw(call: Call) -> dict:
    """Result: `{"ok": true, "application_id", "status"}` (status `withdrawn`). 409 `workflow` when the diagram
    does not allow it (for example a second withdrawal). 404 for an unknown application."""
    application_id = _application(call)
    intake.withdraw(call.rt, application_id, by=call.user["user_id"])
    return _status_result(call, application_id)


@operation("parties.search", "GET", "/parties", summary="Find parties by a part of the legal name")
def search_parties(call: Call) -> dict:
    """Result: `{"items": [{"party_id", "legal_name", "party_kind"}]}`, sorted by `legal_name` then `party_id`.
    Query: `q`, a part of the legal name, with no case. An empty `q` gives every party."""
    needle = call.query.get("q", "").strip().casefold()
    items = []
    for row in call.rt.conn.execute("SELECT id FROM party ORDER BY rowid").fetchall():  # read model
        facts = current_values(call, "party", row[0])
        name = facts.get("legal_name")
        if name is not None and needle in str(name).casefold():
            items.append({"party_id": row[0], "legal_name": name, "party_kind": facts.get("party_kind")})
    items.sort(key=lambda item: (str(item["legal_name"]).casefold(), item["party_id"]))
    return {"items": items}

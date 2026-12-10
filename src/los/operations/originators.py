"""Record documented originator profiles and request involvement."""

import json
from datetime import date

from los.db.connection import transaction
from los.errors import FactError
from los.operations.registry import Call, NotFound, operation
from los.originator_evidence import strict_date, valid_identifier
from los.services.intake import create_row
from los.spec import implements
from los.types import new_id


def _scope(call):
    row = call.rt.conn.execute(
        "SELECT application_id FROM credit_request WHERE id=?", (call.path["credit_request_id"],)
    ).fetchone()
    if not row or row["application_id"] != call.path["application_id"]:
        raise NotFound("There is no credit request for this application.")
    return call.path["credit_request_id"]


def _basis(value, *, profile=False):
    if not isinstance(value, dict):
        raise FactError("A documented evidence record is required.")
    required = ("source", "effective_from", "attested_on") if profile else ("source", "effective_from", "assessed_on")
    for key in required:
        if not isinstance(value.get(key), str) or not value[key].strip():
            raise FactError(f"Evidence needs {key}.")
    start = strict_date(value["effective_from"])
    examined = strict_date(value["attested_on" if profile else "assessed_on"])
    raw_end = value.get("effective_to")
    end = strict_date(raw_end) if raw_end is not None else None
    if start is None or examined is None or (raw_end is not None and end is None):
        raise FactError("Evidence dates must be strict ISO calendar dates.")
    if (end and end < start) or examined < start:
        raise FactError("Evidence dates are inconsistent.")
    if not profile and value.get("acted_as_mlo") is not True:
        raise FactError("Record actual mortgage origination involvement.")
    return value


def _same(call, entity, key, expected):
    for attr, value in expected.items():
        fact = call.rt.store.get(entity, key, attr)
        current = fact.value if fact else None
        if json.dumps(current, sort_keys=True) != json.dumps(value, sort_keys=True):
            return False
    return True


def _put(call, entity, key, attr, value):
    call.rt.store.set(
        entity,
        key,
        attr,
        value,
        source="document",
        collected_by=call.user["user_id"],
        change_reason="Documented evidence",
    )


@operation(
    "originators.record_involvement",
    "POST",
    "/applications/{application_id}/credit-requests/{credit_request_id}/originator-involvements",
    summary="Record documented originator involvement",
    roles=("loan_officer", "compliance"),
    body={"originator_user_id": "Id", "nmlsr_identifier": "Text?", "reporting_basis": "Object"},
)
@implements("114")
def record_involvement(call: Call) -> dict:
    """Record an individual's actual involvement on the specified request from documented evidence.

    The sources and dates are staff attestations, not a check against a registry. A later
    assessment can document earlier responsibility without changing a locked register.
    Exact replays return the original involvement ID and retain its actor and time.
    """
    request_id = _scope(call)
    basis = _basis(call.body["reporting_basis"])
    if date.fromisoformat(basis["assessed_on"]) > call.rt.clock.today():
        raise FactError("The assessment date cannot be in the future.")
    person = call.body["originator_user_id"]
    user = call.rt.conn.execute("SELECT roles FROM app_user WHERE user_id=?", (person,)).fetchone()
    if not user:
        raise NotFound("There is no such user.")
    if "loan_officer" not in json.loads(user["roles"]):
        raise FactError("The documented originator must be an eligible loan officer.")
    identifier = call.body.get("nmlsr_identifier")
    if identifier is not None and not valid_identifier(identifier):
        raise FactError("The assigned identifier must be an unpadded nonzero ASCII number of at most 9 digits.")
    if identifier is not None and basis.get("identifier_not_assigned") is True:
        raise FactError("An assigned identifier contradicts the unassigned assessment.")
    if identifier and (not isinstance(basis.get("identifier_source"), str) or not basis["identifier_source"].strip()):
        raise FactError("The assigned identifier needs documented evidence.")
    if not isinstance(basis.get("primary_responsibility"), bool):
        raise FactError("Record the primary responsibility assessment.")
    with transaction(call.rt.conn):
        rows = call.rt.conn.execute(
            "SELECT id FROM mortgage_originator_involvement WHERE credit_request_id=? ORDER BY created_at,id",
            (request_id,),
        ).fetchall()
        expected = {"originator_user_id": person, "nmlsr_identifier": identifier or None, "reporting_basis": basis}
        for row in rows:
            if _same(call, "mortgage_originator_involvement", row["id"], expected):
                return {"ok": True, "involvement_id": row["id"]}
        key = create_row(
            call.rt,
            "mortgage_originator_involvement",
            by=call.user["user_id"],
            parents={"credit_request_id": request_id},
            entity_id=new_id(),
        )
        _put(call, "mortgage_originator_involvement", key, "originator_user_id", person)
        if identifier:
            _put(call, "mortgage_originator_involvement", key, "nmlsr_identifier", identifier)
        _put(call, "mortgage_originator_involvement", key, "reporting_basis", basis)
    return {"ok": True, "involvement_id": key}


@operation(
    "originators.involvements",
    "GET",
    "/applications/{application_id}/credit-requests/{credit_request_id}/originator-involvements",
    summary="Read originator involvement",
    roles=("loan_officer", "compliance", "underwriter", "approver", "closer", "customer_service_rep", "examiner"),
)
def involvements(call: Call) -> dict:
    """List the assessed originator involvement and sources for the exact request."""
    request_id = _scope(call)
    rows = call.rt.conn.execute(
        "SELECT id, created_by, created_at FROM mortgage_originator_involvement WHERE credit_request_id=?",
        (request_id,),
    ).fetchall()
    items = []
    for row in rows:
        item = {"involvement_id": row["id"], "recorded_by": row["created_by"], "recorded_at": row["created_at"]}
        for attr in ("originator_user_id", "nmlsr_identifier", "reporting_basis"):
            fact = call.rt.store.get("mortgage_originator_involvement", row["id"], attr)
            item[attr] = fact.value if fact else None
        items.append(item)
    return {"items": items}


@operation(
    "originators.record_profile",
    "POST",
    "/officers/{user_id}/originator-profile",
    summary="Record attested originator profile",
    roles=("compliance",),
    body={"nmlsr_identifier": "Text", "assignment_evidence": "Object"},
)
@implements("114")
def record_profile(call: Call) -> dict:
    """Record an officer profile with a documentary identifier and its effective evidence.

    A current profile alone does not establish the originator of any specific request.
    """
    person = call.path["user_id"]
    if not call.rt.conn.execute("SELECT 1 FROM app_user WHERE user_id=?", (person,)).fetchone():
        raise NotFound("There is no such user.")
    user = call.rt.conn.execute("SELECT roles FROM app_user WHERE user_id=?", (person,)).fetchone()
    if "loan_officer" not in json.loads(user["roles"]):
        raise FactError("The profile must identify an eligible loan officer.")
    basis = _basis(call.body["assignment_evidence"], profile=True)
    if date.fromisoformat(basis["attested_on"]) > call.rt.clock.today():
        raise FactError("The attestation date cannot be in the future.")
    if not valid_identifier(call.body["nmlsr_identifier"]):
        raise FactError("The assigned identifier must be an unpadded nonzero ASCII number of at most 9 digits.")
    with transaction(call.rt.conn):
        expected = {
            "officer_user_id": person,
            "nmlsr_identifier": call.body["nmlsr_identifier"],
            "assignment_evidence": basis,
        }
        rows = call.rt.conn.execute("SELECT id FROM loan_officer_originator_profile ORDER BY created_at,id").fetchall()
        for row in rows:
            if _same(call, "loan_officer_originator_profile", row["id"], expected):
                return {"ok": True, "profile_id": row["id"]}
        key = create_row(
            call.rt, "loan_officer_originator_profile", by=call.user["user_id"], parents={}, entity_id=new_id()
        )
        _put(call, "loan_officer_originator_profile", key, "officer_user_id", person)
        _put(call, "loan_officer_originator_profile", key, "nmlsr_identifier", call.body["nmlsr_identifier"])
        _put(call, "loan_officer_originator_profile", key, "assignment_evidence", basis)
    return {"ok": True, "profile_id": key}


@operation(
    "originators.profiles",
    "GET",
    "/officers/{user_id}/originator-profile",
    summary="Read attested originator profiles",
    roles=("loan_officer", "compliance", "underwriter", "approver", "closer", "customer_service_rep", "examiner"),
)
def profiles(call: Call) -> dict:
    """List an officer's documented profile records without asserting registry verification."""
    person = call.path["user_id"]
    if not call.rt.conn.execute("SELECT 1 FROM app_user WHERE user_id=?", (person,)).fetchone():
        raise NotFound("There is no such user.")
    items = []
    for row in call.rt.conn.execute("SELECT id, created_by, created_at FROM loan_officer_originator_profile"):
        owner = call.rt.store.get("loan_officer_originator_profile", row["id"], "officer_user_id")
        if not owner or owner.value != person:
            continue
        item = {"profile_id": row["id"], "recorded_by": row["created_by"], "recorded_at": row["created_at"]}
        for attr in ("nmlsr_identifier", "assignment_evidence"):
            fact = call.rt.store.get("loan_officer_originator_profile", row["id"], attr)
            item[attr] = fact.value if fact else None
        items.append(item)
    return {"items": items}

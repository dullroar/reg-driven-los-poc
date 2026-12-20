"""Record documented originator profiles and request involvement."""

import hashlib
import json
from datetime import date

from los.db.connection import transaction
from los.errors import FactError
from los.operations.registry import Call, NotFound, operation, unavailable_role_review
from los.originator_evidence import strict_date, valid_identifier
from los.services.intake import create_row
from los.spec import implements
from los.suite_data import read_los_policy_adoption
from los.types import new_id


def _scope(call):
    row = call.rt.conn.execute(
        "SELECT application_id FROM credit_request WHERE id=?", (call.path["credit_request_id"],)
    ).fetchone()
    if not row or row["application_id"] != call.path["application_id"]:
        raise NotFound("There is no credit request for this application.")
    return call.path["credit_request_id"]


def _locked_correction_policy(rt):
    """Select the policy for this correction act; preserve verified pre-adoption behavior."""
    state = read_los_policy_adoption(
        rt.conn,
        "lender.d14.locked_amendment",
        rt.clock.today(),
        unit="none",
        selector="event_date",
        value_type="text",
    )
    return state.status == "before_adoption" or (
        state.status == "active"
        and state.selected is not None
        and state.selected.value == "retain locked original and linked amendment proposal"
    )


def _correction_policy(rt, action):
    """Check action-date selection separately from the correction act."""
    checks = (
        ("lender.d14.action_date_originator", action, "decision_date", "primary responsibility at action date"),
        (
            "lender.d14.independent_correction",
            rt.clock.today(),
            "event_date",
            "compliance specialist independently approves correction",
        ),
        (
            "lender.d14.source_reason_lineage",
            rt.clock.today(),
            "event_date",
            "source reason and superseded assignment required",
        ),
    )
    for key, day, selector, expected in checks:
        state = read_los_policy_adoption(rt.conn, key, day, unit="none", selector=selector, value_type="text")
        if state.status != "before_adoption" and not (
            state.status == "active" and state.selected is not None and state.selected.value == expected
        ):
            return False
    return True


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
            "SELECT id FROM mortgage_originator_involvement WHERE credit_request_id=? ORDER BY created_at,rowid",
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
        item["fact_ids"] = {}
        for attr in ("originator_user_id", "nmlsr_identifier", "reporting_basis"):
            fact = call.rt.store.get("mortgage_originator_involvement", row["id"], attr)
            item[attr] = fact.value if fact else None
            item["fact_ids"][attr] = fact.fact_id if fact else None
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
        rows = call.rt.conn.execute(
            "SELECT id FROM loan_officer_originator_profile ORDER BY created_at,rowid"
        ).fetchall()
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


@operation(
    "originators.correct",
    "POST",
    "/applications/{application_id}/credit-requests/{credit_request_id}/originator-corrections",
    summary="Review an originator evidence correction",
    roles=("compliance",),
    body={
        "quarter": "Text",
        "action_date": "Date",
        "prior_involvement_id": "Id",
        "prior_basis_fact_id": "Int",
        "successor_involvement_id": "Id",
        "successor_basis_fact_id": "Int",
        "prior_versions": "Object",
        "successor_versions": "Object",
        "source": "Text",
        "reason": "Text",
    },
)
@unavailable_role_review("The locked-amendment policy or dated role catalog needs review.")
def correct(call: Call) -> dict:
    """Approve a sourced correction by an independent compliance user. A locked row only gets a pending proposal.

    The prior and successor are staff attestations; neither establishes external registry verification. This does
    not decide purchased-loan exceptions or submit a report. Exact retries return the same correction.
    """
    from los.errors import WorkflowError
    from los.reports import hmda

    request_id = _scope(call)
    b = call.body
    quarter = b["quarter"]
    start, end = hmda.quarter_bounds(quarter)
    action = b["action_date"]
    if not start <= action <= end or not b["source"].strip() or not b["reason"].strip():
        raise FactError("The action date, correction source and reason are required.")
    if b["prior_involvement_id"] == b["successor_involvement_id"]:
        raise FactError("The correction needs a distinct successor involvement.")
    conn = call.rt.conn
    # Serialize the evidence read, uniqueness check and optional row rebuild.
    own = not conn.in_transaction
    if own:
        conn.execute("BEGIN IMMEDIATE")
    try:
        previous = conn.execute(
            "SELECT * FROM hmda_originator_correction WHERE prior_involvement_id=? AND prior_basis_fact_id=?",
            (b["prior_involvement_id"], b["prior_basis_fact_id"]),
        ).fetchone()
        fields = (
            "quarter",
            "prior_involvement_id",
            "prior_basis_fact_id",
            "successor_involvement_id",
            "successor_basis_fact_id",
            "source",
            "reason",
        )
        if previous:
            if (
                previous["credit_request_id"] != request_id
                or previous["application_id"] != call.path["application_id"]
                or previous["action_date"] != action.isoformat()
                or previous["reviewer"] != call.user["user_id"]
                or any(previous[k] != (b[k].strip() if k in ("source", "reason") else b[k]) for k in fields)
            ):
                raise WorkflowError("A different correction already uses this evidence.")
            if any(
                json.loads(previous[f"{prefix}_versions"]) != b[f"{prefix}_versions"]
                for prefix in ("prior", "successor")
            ):
                raise WorkflowError("The evidence versions do not match the original correction.")
            result = {"correction_id": previous["correction_id"], "disposition": previous["disposition"]}
        else:
            if hmda.is_locked(call.rt, quarter) and not _locked_correction_policy(call.rt):
                raise WorkflowError("The dated locked-amendment policy is unavailable or needs review.")
            if not _correction_policy(call.rt, action):
                raise WorkflowError("The dated originator correction policy is unavailable or needs review.")
            stored = conn.execute(
                'SELECT r."row", l.sources FROM hmda_register_row r JOIN hmda_register_lineage l '
                "USING (credit_request_id,quarter) WHERE r.credit_request_id=? AND r.application_id=? AND r.quarter=?",
                (request_id, call.path["application_id"], quarter),
            ).fetchone()
            if not stored:
                raise WorkflowError("A stored row and its lineage are required.")
            row = json.loads(stored["row"])
            if row.get("action_date") != action.isoformat():
                raise WorkflowError("The stored action date does not match.")
            actual = call.rt.store.get("application", call.path["application_id"], "action_taken_date")
            if actual is None or actual.value != action:
                raise WorkflowError("The current action date does not match the stored row.")
            used = conn.execute(
                "SELECT 1 FROM hmda_originator_correction WHERE successor_involvement_id=?",
                (b["successor_involvement_id"],),
            ).fetchone()
            if used:
                raise WorkflowError("The successor already belongs to another correction.")
            lineage = json.loads(stored["sources"])
            if not any(
                x.get("kind") == "fact" and x.get("id") == actual.fact_id for x in lineage.get("action_date", [])
            ):
                raise WorkflowError("The stored row does not contain the current action date fact.")
            original_sources = lineage.get("fig:95", [])
            if not any(x.get("kind") == "fact" and x.get("id") == b["prior_basis_fact_id"] for x in original_sources):
                raise WorkflowError("The stored row does not rely on the prior evidence version.")
            for prefix in ("prior", "successor"):
                key = b[f"{prefix}_involvement_id"]
                inv = conn.execute(
                    "SELECT * FROM mortgage_originator_involvement WHERE id=? AND credit_request_id=?",
                    (key, request_id),
                ).fetchone()
                fact = call.rt.store.get("mortgage_originator_involvement", key, "reporting_basis") if inv else None
                if not inv or not fact or fact.fact_id != b[f"{prefix}_basis_fact_id"]:
                    raise WorkflowError("The exact current involvement and basis fact are required.")
                if inv["created_by"] == call.user["user_id"] or fact.collected_by == call.user["user_id"]:
                    raise WorkflowError("The reviewer must differ from both evidence authors.")
                versions = {}
                for attr in ("originator_user_id", "nmlsr_identifier", "reporting_basis"):
                    version = call.rt.store.get("mortgage_originator_involvement", key, attr)
                    versions[attr] = version.fact_id if version else None
                    if version and version.collected_by == call.user["user_id"]:
                        raise WorkflowError("The reviewer must differ from all evidence authors.")
                    if (
                        prefix == "prior"
                        and version
                        and not any(
                            x.get("kind") == "fact" and x.get("id") == version.fact_id for x in original_sources
                        )
                    ):
                        raise WorkflowError("The stored row does not contain the exact prior versions.")
                if versions != b[f"{prefix}_versions"]:
                    raise WorkflowError("The involvement evidence versions are stale.")
                basis = _basis(fact.value)
                if basis.get("primary_responsibility") is not True:
                    raise WorkflowError("Both assessments must assert primary responsibility.")
                begin, until = strict_date(basis["effective_from"]), strict_date(basis.get("effective_to"))
                if begin > action or (until and until < action):
                    raise WorkflowError("Both assessments must cover the action date.")
            key = new_id()
            disposition = "pending_locked" if hmda.is_locked(call.rt, quarter) else "applied"
            conn.execute(
                "INSERT INTO hmda_originator_correction VALUES "
                "(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    key,
                    call.path["application_id"],
                    request_id,
                    quarter,
                    action.isoformat(),
                    actual.fact_id,
                    b["prior_involvement_id"],
                    b["prior_basis_fact_id"],
                    b["successor_involvement_id"],
                    b["successor_basis_fact_id"],
                    json.dumps(b["prior_versions"], sort_keys=True),
                    json.dumps(b["successor_versions"], sort_keys=True),
                    b["source"].strip(),
                    b["reason"].strip(),
                    call.user["user_id"],
                    call.rt.clock.now().isoformat(),
                    disposition,
                    stored["row"],
                    stored["sources"],
                ),
            )
            if disposition == "applied":
                hmda.rebuild_request(
                    call.rt, quarter, request_id, by=call.user["user_id"], user_roles=call.user["roles"]
                )
            result = {"correction_id": key, "disposition": disposition}
        if own:
            conn.commit()
        return result
    except BaseException:
        if own:
            conn.rollback()
        raise


@operation(
    "originators.corrections",
    "GET",
    "/applications/{application_id}/credit-requests/{credit_request_id}/originator-corrections",
    summary="Read reviewed originator corrections",
    roles=("compliance", "examiner"),
)
def corrections(call: Call) -> dict:
    """Read correction metadata and SHA-256 digests; examiner is read-only."""
    request = _scope(call)
    rows = call.rt.conn.execute(
        "SELECT * FROM hmda_originator_correction WHERE application_id=? AND credit_request_id=? "
        "ORDER BY reviewed_at, rowid",
        (call.path["application_id"], request),
    ).fetchall()
    items = []
    for row in rows:
        item = dict(row)
        for key in ("original_row", "original_lineage"):
            item[f"{key}_sha256"] = hashlib.sha256(item.pop(key).encode("utf-8")).hexdigest()
        current = call.rt.conn.execute(
            'SELECT r."row", l.sources FROM hmda_register_row r JOIN hmda_register_lineage l '
            "USING (credit_request_id,quarter) WHERE r.credit_request_id=? AND r.quarter=?",
            (request, row["quarter"]),
        ).fetchone()
        item["current_row_sha256"] = hashlib.sha256(current["row"].encode("utf-8")).hexdigest() if current else None
        item["current_lineage_sha256"] = (
            hashlib.sha256(current["sources"].encode("utf-8")).hexdigest() if current else None
        )
        if "compliance" not in call.user["roles"]:
            for key in ("source", "reason", "reviewer", "prior_versions", "successor_versions"):
                item.pop(key)
        items.append(item)
    return {"items": items}

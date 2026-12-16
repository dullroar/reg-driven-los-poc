"""The OpenAPI document, made from the operation registry. It holds no rule of the product.

The registry gives the path, the method, the roles, the summary and the body fields. The docstring of the operation
function gives the text. This module adds what the registry does not hold: the query values and a body example.
A new operation appears in the document with no change here. Add a row to `QUERY` when it reads a query value, and
a row to `EXAMPLES` for a better example than the one that the types give.
"""

from __future__ import annotations

import csv
import inspect
import re
from pathlib import Path
from typing import Any

from los.operations import Operation, all_operations
from los.operations.registry import _outside_appraiser_reads

PREFIX = "/api/v1"
USER_HEADER = "X-LOS-User"
ERROR_REF = "#/components/schemas/Error"
SWAGGER_PAGE = Path(__file__).resolve().parents[1] / "web" / "templates" / "api_docs" / "page.html"
SWAGGER_FILES = Path(__file__).resolve().parents[1] / "web" / "static" / "vendor" / "swagger-ui"
DEFAULT_REFERENCE = Path(__file__).resolve().parents[3] / "data" / "reference"

DECIMAL_TEXT = r"^-?\d+(\.\d+)?$"
TYPES: dict[str, dict[str, Any]] = {
    "Id": {"type": "string", "description": "The ID of a thing, as text."},
    "Code": {"type": "string", "description": "A code of a code set, as text."},
    "Text": {"type": "string", "description": "Text."},
    "Money": {"type": "string", "pattern": r"^-?\d+(\.\d{1,2})?$", "description": "Money, as text. Never a number."},
    "Rate": {"type": "string", "pattern": DECIMAL_TEXT, "description": "A rate, as text. Never a number."},
    "Ratio": {"type": "string", "pattern": DECIMAL_TEXT, "description": "A ratio, as text. Never a number."},
    "Decimal": {"type": "string", "pattern": DECIMAL_TEXT, "description": "A decimal value, as text."},
    "Int": {"type": "integer", "description": "A whole number."},
    "Year": {"type": "integer", "description": "A year."},
    "Bool": {"type": "boolean", "description": "`true` or `false`."},
    "Date": {"type": "string", "format": "date", "description": "An ISO date."},
    "Timestamp": {"type": "string", "format": "date-time", "description": "An ISO time with an offset."},
    "Tri": {"type": "string", "enum": ["Y", "N", "Unknown"], "description": "`Y`, `N` or `Unknown`."},
    "Record": {"type": "string", "description": "A JSON record, as text."},
    "Object": {"type": "object", "description": "A JSON object. The description of the operation says its parts."},
    "List": {"type": "array", "items": {}, "description": "A JSON list. The description of the operation says more."},
}
TYPE_EXAMPLES: dict[str, Any] = {
    "Id": "example-id",
    "Code": "example_code",
    "Text": "Example text",
    "Money": "1250.50",
    "Rate": "6.500",
    "Ratio": "0.8000",
    "Decimal": "1.5",
    "Int": 12,
    "Year": 2027,
    "Bool": True,
    "Date": "2027-03-01",
    "Timestamp": "2027-03-01T09:30:00-06:00",
    "Tri": "Unknown",
    "Record": "{}",
    "Object": {},
    "List": [],
}

PATH_PARAMETERS = {
    "application_id": "The ID of the application.",
    "attribute": "The name of an attribute of the entity.",
    "batch_id": "The number of the interface batch.",
    "change_id": "The ID of the proposed change of a parameter.",
    "child_entity": "The name of the child entity in the catalog.",
    "code_set": "The name of the code set.",
    "collateral_id": "The ID of the collateral.",
    "communication_id": "The ID of the stored communication.",
    "control_id": "The ID of the request for a compensating control.",
    "credit_request_id": "The ID of the credit request.",
    "decision_id": "The ID of the credit decision.",
    "determination_id": "The number of the determination.",
    "disbursement_id": "The ID of the disbursement.",
    "entity": "The name of the entity in the catalog.",
    "entity_id": "The ID of the entity row.",
    "gate_id": "The ID of the gate, for example `G-05`.",
    "loan_id": "The ID of the loan.",
    "name": "The name of the parameter.",
    "notice_id": "The ID of the notice, for example `N-01`.",
    "override_id": "The number of the override.",
    "party_id": "The ID of the party.",
    "quarter": "The quarter, for example `2027Q1`.",
    "spec_id": "An ID of the specification, for example `AR-05`.",
    "task_id": "The number of the task.",
    "user_id": "The ID of the demonstration user.",
    "valuation_id": "The ID of the valuation.",
    "year": "The calendar year, for example `2027`.",
}

_PERIOD = [
    ("period_start", True, "The first day of the period (ISO date)."),
    ("period_end", True, "The last day of the period (ISO date)."),
]
# Operation to `(name, required, description)` of each query value.
QUERY: dict[str, list[tuple[str, bool, str]]] = {
    "applications.list": [
        ("status", False, "Keep the applications with this status."),
        ("assigned_to", False, "A user ID, or `me`. Keep the applications of this user."),
        ("open", False, "`true` keeps the applications with no final status. `false` keeps all."),
        ("number", False, "A whole application number, with no case. Keep the application with this number."),
    ],
    "credit_reports.list": [
        ("simulator_range", False, "`true` includes the fictional score simulator range when available."),
    ],
    "citations.resolve": [("citation", False, "Citation text to resolve. Defaults to empty text.")],
    "gates.stop_advice": [("code", False, "Gate blocker code. Unknown codes receive general review guidance.")],
    "closing.get": [("consummation_date", False, "The day of consummation (ISO date). The default is today.")],
    "hmda.lar_file": [("draft", False, "`true` makes a draft file when a quarter of the year is not locked.")],
    "gates.check": [
        ("credit_request_id", False, "Required for G-01. G-02 can use it."),
        ("fee_type", False, "Required for G-01."),
        ("decision", False, "G-03 can use it."),
        ("decision_id", False, "Required for G-04."),
        ("consummation_date", False, "G-05 can use it (ISO date). The default is today."),
        ("disbursement_id", False, "Required for G-06."),
        ("loan_id", False, "Required for G-07."),
    ],
    "monitoring.get": [("party_id", True, "The ID of the party.")],
    "names.resolve": [("refs", False, "References `<kind>:<id>` with a comma between them.")],
    "notices.preview": [
        ("credit_request_id", False, "Select the credit request for a request-scoped notice or disclosure."),
        ("recipient_party_id", False, "Select a recipient for N-01, N-12 or N-13."),
        ("joint_recipient_party_id", False, "The second recipient of a shared-address, score-free N-12 notice."),
    ],
    "parties.search": [("q", False, "A part of the legal name. An empty value gives each party.")],
    "regimes.dashboard": [
        ("only", False, "`problems` keeps the applications with a problem."),
        ("regime", False, "A regime. Use it to filter by one regime."),
        ("status", False, "Keep the applications with this status."),
        ("assigned_to", False, "A user ID. Keep the applications of this user."),
    ],
    "reports.board": _PERIOD,
    "reports.overrides": _PERIOD,
    "reports.ybs": _PERIOD,
    "tasks.list": [("status", False, "The status of the tasks. The default is `open`.")],
}

_TERMS = {
    "amount": "250000.00",
    "rate": "6.500",
    "maturity_date": "2057-03-01",
    "first_payment_date": "2027-04-01",
    "accrual_basis": "actual_365",
    "payment_frequency": "monthly",
    "payment_amount": "1580.17",
}
# One body for each operation that has body fields. Each value is invented.
EXAMPLES: dict[str, dict[str, Any]] = {
    "applications.add_child": {
        "values": {"address_type": "residence", "line1": "100 Example Lane", "city": "Exampleton", "state": "IA"},
        "source": "applicant_stated",
    },
    "applications.add_collateral": {
        "collateral": {"collateral_type": "dwelling_1_4", "state": "IA", "county_fips": "19169"},
        "link": {"lien_position": "1"},
    },
    "applications.add_credit_request": {
        "facts": {"requested_amount": "250000.00", "credit_form": "closed_end", "product_id": "rural_home"},
        "purposes": [
            {
                "use_of_proceeds": "purchase_dwelling",
                "amount": "250000.00",
                "purpose_class": "personal_family_household",
            }
        ],
    },
    "applications.add_party": {
        "party": {"party_kind": "individual", "legal_name": "Rowan Example"},
        "role": "applicant",
        "liability": "primary",
        "signs_note": True,
    },
    "applications.assign": {"assigned_officer_user_id": "u-officer", "change_reason": "A new territory."},
    "applications.create": {"channel": "in_person"},
    "applications.intent_to_proceed": {"method": "in_person", "who": "Rowan Example"},
    "applications.items_supplied": {"items": ["tax_return"]},
    "applications.mark_incomplete": {"missing_items": ["tax_return"]},
    "applications.price": {
        "terms": {
            "note_rate": "6.500",
            "rate_type": "fixed",
            "accrual_basis": "actual_365",
            "rate_set_date": "2027-03-01",
        }
    },
    "clock.set": {"advance_days": 1},
    "closing.consummate": {"consummation_date": "2027-03-20"},
    "closing.record_executed_terms": {"terms": _TERMS},
    "credit_reports.pull": {"permissible_purpose": "credit_transaction", "application_id": "s01-app-1"},
    "deadlines.record_condition": {"condition": "lending_limit_checked", "note": "Checked the lending limit."},
    "decisions.record": {"decision": "approve", "risk_rating": 4, "approved_terms": {"s01-cr-1": _TERMS}},
    "decisions.record_compensating_control": {
        "pair": "enter_facts_vs_approve",
        "reason": "Only one person was at the office.",
        "first_users": ["u-officer"],
        "second_user": "u-uw1",
    },
    "decisions.record_notice_receipt": {"received_on": "2027-03-05"},
    "decisions.send_notice": {"method": "in_person"},
    "determinations.approve_override": {"authority": "Credit policy, part 4"},
    "determinations.request_override": {"outcome": "consumer", "reason": "The file shows it."},
    "disbursements.authorize": {
        "loan_id": "example-loan-id",
        "amount": "250000.00",
        "payee": "Example Title Co",
        "payee_verification": "call-back",
    },
    "disbursements.change_payee": {
        "payee": "Example Farm Supply",
        "payee_verification": "invoice check",
        "reason": "A new invoice.",
    },
    "documents.record": {"document_type": "tax_return", "source": "applicant"},
    "documents.request_verification": {"credit_request_id": "s01-cr-1", "document_type": "tax_return"},
    "facts.record": {
        "values": {"existing_exposure": "0.00"},
        "source": "applicant_stated",
        "change_reason": "The applicant corrected the value.",
    },
    "fees.charge": {"credit_request_id": "s01-cr-1", "fee_type": "credit_report", "amount": "45.00"},
    "hmda.document_exclusion": {"credit_request_id": "s01-cr-1", "reason": "Temporary financing."},
    "jobs.run_daily": {"today": "2027-03-02"},
    "loans.book": {
        "booked_terms": _TERMS,
        "classification": {
            "gl_account_map": {"loan": "1100"},
            "call_report_category": "RC-C 4",
            "cecl_segment": "residential_real_estate",
            "risk_weight": "50",
        },
    },
    "monitoring.record": {"party_id": "example-party-id", "values": {}},
    "notices.record_receipt": {"received_on": "2027-03-05", "receipt_note": "The applicant signed the receipt."},
    "notices.send": {"recipient_party_id": "example-party-id", "method": "in_person"},
    "score_notice_basis.record": {
        "credit_request_id": "example-request-id",
        "party_id": "example-party-id",
        "evidence": {
            "route": "d",
            "report_id": "example-report-id",
            "score_id": "example-score-id",
            "provider": "Example Agency",
        },
    },
    "parameters.propose": {"new_value": "45", "effective_from": "2027-04-01", "source": "Board decision of 2027-03-01"},
    "parties.add_relationship": {
        "to_party_id": "example-party-id",
        "values": {"relationship_type": "owns", "ownership_pct": "0.6000"},
    },
    "reports.receive_batch": {"records": [{"amount": "10.25"}, {"amount": "20.25"}]},
    "reviews.committee_decision": {"upheld": True, "reasons": ["credit_history"]},
    "reviews.evaluator_engaged": {"evaluator": "Evaluator A"},
    "reviews.evaluator_list_sent": {"evaluators": ["Evaluator A", "Evaluator B", "Evaluator C"]},
    "reviews.request": {"received_on": "2027-04-20"},
    "reviews.schedule_committee": {"meeting_date": "2027-05-15"},
    "underwriting.add_exception": {"standard": "ltv", "compensating_factors": "Strong repayment history."},
    "underwriting.record_standards": {
        "standards": [{"standard": "ltv", "measured": "80", "threshold": "90", "met": True}]
    },
    "valuations.complete": {
        "facts": {
            "valuation_kind": "appraisal",
            "value": "310000.00",
            "value_basis": "as_is",
            "effective_date": "2027-03-01",
            "credential": "state_certified",
            "independence_attestation": "true",
            "no_target_value_certification": "true",
        }
    },
    "valuations.order": {"evaluator_party_id": "inst-party-appraiser"},
}

# Status to the codes of the table "Results and errors" of `docs/api.md`.
ERRORS: dict[int, dict[str, str]] = {
    400: {
        "bad_request": "The body or the query is not well formed. A body with an unknown field, with no required "
        "field or with a number with a fraction is refused. `fields` maps a field to a message."
    },
    401: {"no_user": "No user, or a user that does not exist."},
    403: {
        "role": "The user lacks the role.",
        "control": "A control refuses (authority, separation of duties). The body has `spec_ids`.",
        "restricted": "The restricted store refuses (MI-2). The store writes its access log first.",
    },
    404: {"not_found": "The operation or the thing does not exist."},
    409: {
        "workflow": "The state diagram does not allow the act.",
        "gate_blocked": "A gate blocks. The body has `blockers`: each with `code`, `text`, `spec_id`.",
    },
    422: {"invalid_fact": "A fact is not valid, or a value does not decode to its type. `fields` has the messages."},
}
# The text of an operation names an error such as: 403 `control`.
_NAMED_ERROR = re.compile(r"\b(400|403|404|409|422)\b(?:\s+`(\w+)`)?")


def _role_labels(reference_dir: str | Path | None) -> dict[str, str]:
    path = Path(reference_dir or DEFAULT_REFERENCE) / "roles.csv"
    with path.open(encoding="utf-8", newline="") as handle:
        return {row["role"]: row["label"] for row in csv.DictReader(handle)}


def _roles_text(op: Operation, labels: dict[str, str]) -> str:
    if op.public:
        return "Roles: no user is needed."
    if op.roles:
        return f"Roles: {', '.join(labels.get(role, role) for role in op.roles)}."
    if _outside_appraiser_reads(op, ["appraiser"]):
        return f"Roles: any user, but not a user with only the role {labels.get('appraiser', 'appraiser')}."
    return "Roles: any user."


def _error_codes(op: Operation, doc: str) -> dict[int, set[str]]:
    """The errors that the operation can give: from its form, and from the errors that its text names."""
    post = op.method == "POST"
    query = op.name in QUERY
    found: dict[int, set[str]] = {}

    def add(status: int, *codes: str) -> None:
        found.setdefault(status, set()).update(codes)

    if post or query:
        add(400, "bad_request")
    if not op.public:
        add(401, "no_user")
        if post or op.roles or _outside_appraiser_reads(op, ["appraiser"]):
            add(403, "role")
        if post:
            add(403, "control")
            add(409, "workflow", "gate_blocked")
    if op.name.startswith("monitoring."):
        add(403, "restricted")
    if "{" in op.path or any(kind.startswith("Id") for kind in op.body.values()):
        add(404, "not_found")
    if op.body or query:
        add(422, "invalid_fact")
    for status_text, code in _NAMED_ERROR.findall(doc):
        status = int(status_text)
        known = ERRORS[status]
        add(status, *([code] if code in known else list(known)[:1]))
    return found


def _responses(op: Operation, doc: str) -> dict[str, Any]:
    answers: dict[str, Any] = {
        "200": {
            "description": "Success. The body is the result.",
            "content": {"application/json": {"schema": {"type": "object"}}},
        }
    }
    for status, codes in sorted(_error_codes(op, doc).items()):
        answers[str(status)] = {
            "description": " ".join(f"`{code}`: {text}" for code, text in ERRORS[status].items() if code in codes),
            "content": {"application/json": {"schema": {"$ref": ERROR_REF}}},
        }
    answers["500"] = {"description": "A program fault. It is not caught, and it has no error body."}
    return answers


def _request_body(op: Operation) -> dict[str, Any]:
    properties = {key: dict(TYPES[kind.removesuffix("?")]) for key, kind in op.body.items()}
    required = [key for key, kind in op.body.items() if not kind.endswith("?")]
    schema: dict[str, Any] = {"type": "object", "properties": properties, "additionalProperties": False}
    if required:
        schema["required"] = required
    example = EXAMPLES.get(op.name) or {key: TYPE_EXAMPLES[kind.removesuffix("?")] for key, kind in op.body.items()}
    return {"required": bool(required), "content": {"application/json": {"schema": schema, "example": example}}}


def _parameters(op: Operation) -> list[dict[str, Any]]:
    found = [
        {
            "name": name,
            "in": "path",
            "required": True,
            "description": PATH_PARAMETERS.get(name, f"The value of `{name}` in the path."),
            "schema": {"type": "string"},
        }
        for name in re.findall(r"\{(\w+)\}", op.path)
    ]
    found += [
        {"name": name, "in": "query", "required": required, "description": text, "schema": {"type": "string"}}
        for name, required, text in QUERY.get(op.name, [])
    ]
    return found


def _entry(op: Operation, labels: dict[str, str]) -> dict[str, Any]:
    doc = inspect.getdoc(op.handler) or ""
    entry: dict[str, Any] = {
        "operationId": op.name,
        "tags": [op.name.split(".")[0]],
        "summary": op.summary,
        "description": "\n\n".join(part for part in (f"{op.summary}.", _roles_text(op, labels), doc) if part),
        "x-los-roles": list(op.roles),
        "x-los-public": op.public,
        "security": [] if op.public else [{USER_HEADER: []}],
        "responses": _responses(op, doc),
    }
    parameters = _parameters(op)
    if parameters:
        entry["parameters"] = parameters
    if op.body:
        entry["requestBody"] = _request_body(op)
    return entry


def build_document(reference_dir: str | Path | None = None) -> dict[str, Any]:
    """Make the OpenAPI document of each operation of the registry."""
    labels = _role_labels(reference_dir)
    paths: dict[str, dict[str, Any]] = {}
    operations = all_operations()
    for op in operations:
        paths.setdefault(f"{PREFIX}{op.path}", {})[op.method.lower()] = _entry(op, labels)
    error = {
        "type": "object",
        "required": ["error"],
        "properties": {
            "error": {
                "type": "object",
                "required": ["code", "message"],
                "properties": {
                    "code": {"type": "string", "enum": sorted(code for codes in ERRORS.values() for code in codes)},
                    "message": {"type": "string"},
                    "fields": {"type": "object", "additionalProperties": {"type": "string"}},
                    "spec_ids": {"type": "array", "items": {"type": "string"}},
                    "blockers": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {key: {"type": "string"} for key in ("code", "text", "spec_id")},
                        },
                    },
                },
            }
        },
    }
    return {
        "openapi": "3.1.0",
        "info": {
            "title": "LOS API",
            "version": "1",
            "description": "A proof of concept of a loan origination system. Demonstration data only. Not legal "
            f"advice. Name the acting user in the header {USER_HEADER}. It is a claim and not authentication.",
        },
        "tags": [{"name": tag} for tag in sorted({op.name.split(".")[0] for op in operations})],
        "paths": paths,
        "components": {
            "schemas": {"Error": error},
            "securitySchemes": {
                USER_HEADER: {
                    "type": "apiKey",
                    "in": "header",
                    "name": USER_HEADER,
                    "description": "The ID of a demonstration user, for example `u-officer`. The header is a claim "
                    "and not authentication: any client can send any value. `GET /api/v1/users` lists the users.",
                }
            },
        },
    }

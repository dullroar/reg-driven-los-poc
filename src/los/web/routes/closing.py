"""Closing screens: gate G-05, the executed terms, consummation, disbursement (G-06) and booking (G-07).

Specification Part II sections 3.11, 7.3 and 10 (201, 202, 203). Every act is one operation. A screen shows the
open points of a gate, each with its rule, before the user tries the act.

The texts of the gates and of the errors hold IDs and codes. This module puts them in the words of the screen
(screen standard, parts 3 and 4). A screen shows an act only when the role and the status permit it.
"""

from __future__ import annotations

import re
from decimal import Decimal
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request

from los.web.deps import UserDep, error_context, operate, redirect, render, require_role, stop_error_context
from los.web.forms import plain_message
from los.web.routes.applications import plain

router = APIRouter()

CloserDep = Annotated[dict, Depends(require_role("closer"))]
FundingDep = Annotated[dict, Depends(require_role("funding_authorizer", "funding_releaser"))]
GROUP_LABELS = [
    ("determinations", "Determinations"),
    ("waiting_periods", "Waiting periods"),
    ("disclosures", "Disclosures"),
    ("flood", "Flood"),
    ("stock", "Stock"),
    ("evidence", "Evidence"),
    ("terms", "Terms"),
    ("other", "Other"),
]
TERM_FIELDS = [
    ("amount", "Amount"),
    ("rate", "Rate"),
    ("maturity_date", "Maturity date"),
    ("first_payment_date", "First payment date"),
    ("accrual_basis", "Accrual basis"),
    ("payment_frequency", "Payment frequency"),
    ("payment_amount", "Payment amount"),
]
TERM_LABELS = dict(TERM_FIELDS)
TERM_KINDS = {
    "amount": "number",
    "rate": "number",
    "payment_amount": "number",
    "maturity_date": "date",
    "first_payment_date": "date",
}
CLASS_FIELDS = [
    ("call_report_category", "Call Report category"),
    ("cecl_segment", "CECL segment"),
    ("risk_weight", "Risk weight"),
]
CLASS_CHOICES = {
    "call_report_category": [("RC-C 1.c.(2)(a)", "RC-C 1.c.(2)(a)"), ("RC-C 3", "RC-C 3"), ("RC-C 4", "RC-C 4")],
    "cecl_segment": [
        ("residential_real_estate", "Residential real estate"),
        ("agricultural_production", "Agricultural production"),
        ("farm_real_estate", "Farm real estate"),
        ("farm_operating", "Farm operating"),
    ],
}
CLOSING_STATES = ("approved", "closing_prep", "consummated", "funded", "booked")
# The statuses in which an act of these screens can be done.
TERMS_STATES = ("approved", "closing_prep")
CONSUMMATION_STATE = "closing_prep"
CONSUMMATED_STATES = ("consummated", "funded", "booked")
DISBURSEMENT_STATES = ("consummated", "funded")
BOOKING_STATE = "funded"
DISBURSEMENT_LABELS = {"authorized": "Authorized", "released": "Released"}
# The start of the message of a workflow function that a gate refuses, and the start of each of its blocker codes.
_GATE_MESSAGE = re.compile(r"^The gate (G-\d+) blocks: ")
_GATE_CODE = re.compile(r"(?:^|; )(?=[A-Za-z0-9\-]+_[A-Z0-9_]+: )")
_QUOTED = re.compile(r"'([^']*)'")


def _fail(outcome) -> HTTPException:
    return HTTPException(status_code=outcome.status, detail=error_context(outcome)["message"])


def _posted(form: Any) -> dict[str, str]:
    return {key: text.strip() for key, text in form.items() if isinstance(text, str)}


def _closing_data(request: Request, application_id: str, day: str = "") -> dict:
    outcome = operate(
        request,
        "closing.get",
        path={"application_id": application_id},
        query={"consummation_date": day} if day else None,
    )
    if not outcome.ok:
        raise _fail(outcome)
    return outcome.data


def _codes(request: Request, code_set: str) -> list[dict]:
    outcome = operate(request, "catalog.code_set", path={"code_set": code_set})
    return outcome.data["items"] if outcome.ok else []


def _term_choices(request: Request) -> dict[str, list[dict]]:
    return {
        "accrual_basis": _codes(request, "pricing_terms.accrual_basis"),
        "payment_frequency": _codes(request, "credit_request.payment_frequency"),
    }


def _resolve(request: Request, refs: list[str]) -> dict[str, dict]:
    if not refs:
        return {}
    outcome = operate(request, "names.resolve", query={"refs": ",".join(dict.fromkeys(refs))})
    return {item["ref"]: item for item in outcome.data["items"]} if outcome.ok else {}


# ------------------------------------------------------------------------------------------- the words of a screen


def _context(request: Request, application_id: str, closing: dict) -> dict:
    """The status of the application and the name of each of its records, by ID."""
    outcome = operate(request, "applications.get", path={"application_id": application_id})
    if not outcome.ok:
        raise _fail(outcome)
    data = outcome.data
    refs = {application_id: f"application:{application_id}"}
    for party in data["parties"]:
        refs[party["party_id"]] = refs[party["application_party_id"]] = f"party:{party['party_id']}"
    for item in data["credit_requests"]:
        refs[item["credit_request_id"]] = f"credit_request:{item['credit_request_id']}"
        for link in item["collateral"]:
            refs[link["collateral_id"]] = refs[link["collateral_link_id"]] = f"collateral:{link['collateral_id']}"
    for loan in closing["loans"]:
        if loan["loan_id"]:
            refs[loan["loan_id"]] = f"loan:{loan['loan_id']}"
    found = _resolve(request, list(refs.values()))
    return {
        "status": data["status"],
        "is_final": data["is_final"],
        "known": {key: found[ref]["text"] for key, ref in refs.items() if ref in found},
    }


def _status_labels(request: Request) -> dict[str, str]:
    return {item["code"]: item["label"] for item in _codes(request, "AppStatus")}


def _money(text: str) -> str:
    return f"{Decimal(text):,.2f} USD"


def _point_text(request: Request, blocker: dict, known: dict[str, str]) -> str:
    """One sentence for one blocker of a gate. It shows names and labels, not IDs and codes."""
    code, text = blocker["code"], blocker["text"]
    quoted = _QUOTED.search(text)
    thing = known.get(quoted.group(1), "this record") if quoted else "this record"
    if code.endswith("_INDETERMINATE") or code == "G05_INDETERMINATE_DETERMINATION":
        return f"The outcome for {thing} is not determined. A fact is missing."
    if code.startswith("AR-") and code.endswith("_MISSING"):
        return f"No determination of this rule is on record for {thing}."
    if code.endswith("_NOT_MET"):
        if text.startswith("The event for"):
            return "The event that starts this waiting period is not on record."
        if "status 'missed'" in text:
            return "This condition before closing is not met. Its date passed."
        return "This condition before closing is not met."
    if code.endswith("_TERMS_MISSING"):
        stage = re.search(r"at '(\w+)'", text)
        credit_request = known.get(quoted.group(1), "the credit request") if quoted else "the credit request"
        return f"The {stage.group(1) if stage else 'necessary'} terms of {credit_request} are not recorded."
    if code.endswith("_TERMS_DIFFER"):
        stages = re.search(r"differ between (\w+) and (\w+)", text)
        fields = [label for name, label in TERM_FIELDS if re.search(rf"(?:: |; ){name}: ", text)]
        first, second = stages.groups() if stages else ("first", "second")
        return f"The {first} terms and the {second} terms of {thing} differ in: {', '.join(fields)}."
    if code.endswith("_FLOOD_COVERAGE_SHORT"):
        found = re.search(r"is short on (\S+)\. Required building coverage: (.+?)\. In force: ([\d.]+)\.", text)
        if found:
            day, required, present = found.groups()
            needed = "not determined" if required == "not decided" else _money(required)
            return (
                f"The flood insurance of {thing} is short on {day}. Required building coverage: {needed}. "
                f"In force: {_money(present)}."
            )
    if code == "G05_AT_RISK_DISCLOSURE_MISSING":
        return "A stock purchase has no at-risk disclosure on record."
    if code == "G05_SIGNING_AUTHORITY_MISSING":
        return f"The record has no evidence of signing authority for {thing}."
    if code == "G06_STATUS":
        labels = _status_labels(request)
        status = labels.get(quoted.group(1), "in another status") if quoted else "in another status"
        return f"The application status is {status}. A release needs the status Consummated or Funded."
    if code == "G06_LIEN_POSITION_NOT_CONFIRMED":
        return f"The lien position of {thing} is not confirmed."
    if code == "G06_FLOOD_POLICY_NOT_IN_FORCE":
        return f"{thing} has no evidence of flood insurance in force."
    if code == "G06_HAZARD_INSURANCE_MISSING":
        return f"{thing} has a structure and no hazard insurance in force."
    if code == "G06_AUTHORIZER_IS_RELEASER":
        return "You authorized this disbursement. A second user must release it."
    if code == "G06_PAYEE_CHANGER_IS_RELEASER":
        return "You set the payee of this disbursement. A second user or an approved compensating control is necessary."
    if code == "G07_YBS_FLAGS_MISSING":
        return "The YBS flags of the loan are not set."
    if code.startswith("G07_") and code.endswith("_MISSING"):
        return re.sub(r" of the loan '[^']*'", " of the loan", text)
    if code == "G07_SNAPSHOT_EXISTS":
        return "The origination snapshot of this loan is written already."
    return plain(text, known)


def _points(request: Request, blockers: list[dict], known: dict[str, str]) -> list[dict]:
    """The blockers of a gate as the screen shows them: a sentence, the rule and the citation."""
    rules = _resolve(request, [f"spec:{b['spec_id']}" for b in blockers if b.get("spec_id")])
    points = []
    for blocker in blockers:
        rule = rules.get(f"spec:{blocker['spec_id']}", {})
        points.append(
            {
                "text": _point_text(request, blocker, known),
                "next_step": blocker.get("next_step"),
                "spec_id": blocker["spec_id"],
                "rule_name": plain(rule["text"].split(" [")[0]) if rule.get("found") else "",
                "citation": rule.get("citation", ""),
            }
        )
    return points


def _message(request: Request, message: str, known: dict[str, str]) -> str:
    """The message of a failed act in the words of the screen."""
    if "did both duties of the pair" in message:
        return "You did both duties. A second user or an approved compensating control is necessary."
    if message.startswith("The terms miss: "):
        fields = message.removeprefix("The terms miss: ").rstrip(".").split(", ")
        return f"Enter a value for: {', '.join(TERM_LABELS.get(name, name) for name in fields)}."
    field, found, detail = message.partition(": ")
    if found and field in TERM_LABELS:
        return plain_message(TERM_LABELS[field], TERM_KINDS.get(field, "text"), detail)
    labels = _status_labels(request)
    out = _QUOTED.sub(lambda m: labels.get(m.group(1), m.group(0)), message)
    out = re.sub(r"\b(The (?:disbursement|loan|application|credit request)) '[^']*'", r"\1", out)
    return plain(out, known)


def _error(request: Request, outcome, known: dict[str, str]) -> dict:
    """The error of a failed act. A refusal by a gate lists each open point (screen standard, part 4)."""
    error = stop_error_context(request, outcome)
    if error["code"] == "role":
        return error  # the shared helper names the roles
    message, blockers = error["message"], error["blockers"]
    gate = _GATE_MESSAGE.match(message)
    if gate and not blockers:
        blockers = []
        for piece in filter(None, _GATE_CODE.split(message[gate.end() :])):
            code, _, text = piece.partition(": ")
            blockers.append({"code": code, "text": text, "spec_id": gate.group(1)})
    if blockers:
        error["message"] = "The gate does not permit this act now."
        error["blockers"] = [
            {
                "code": b["code"],
                "text": _point_text(request, b, known),
                "spec_id": b["spec_id"],
                "next_step": b.get("next_step"),
            }
            for b in blockers
        ]
    else:
        error["message"] = _message(request, message, known)
    return error


# ------------------------------------------------------------------------------------------------ the overview panel


def closing_panel(request: Request, application_id: str) -> dict:
    outcome = operate(request, "applications.get", path={"application_id": application_id})
    status = outcome.data["status"] if outcome.ok else ""
    return {"show": status in CLOSING_STATES, "status": status, "application_id": application_id}


PANELS = {"50_closing.html": closing_panel}


# ------------------------------------------------------------------------------------------------ closing


def _closing_page(
    request: Request,
    application_id: str,
    *,
    failed=None,
    posted: dict[str, str] | None = None,
):
    day = (posted or {}).get("consummation_date", "") if failed is None else ""
    data = _closing_data(request, application_id, day)
    context = _context(request, application_id, data)
    known = context["known"]
    status = context["status"]
    return render(
        request,
        "closing/show.html",
        status_code=200 if failed is None else failed.status,
        error=None if failed is None else _error(request, failed, known),
        application_id=application_id,
        data=data,
        known=known,
        status=status,
        is_final=context["is_final"],
        consummated=status in CONSUMMATED_STATES,
        terms_open=status in TERMS_STATES,
        consummation_open=status == CONSUMMATION_STATE,
        point_groups=[
            (label, _points(request, data["groups"][key], known))
            for key, label in GROUP_LABELS
            if data["groups"].get(key)
        ],
        term_fields=TERM_FIELDS,
        term_labels=TERM_LABELS,
        choices=_term_choices(request),
        posted=posted or {},
    )


def _closing_done(request: Request, application_id: str, outcome, flash: str, posted: dict[str, str] | None = None):
    if outcome.ok:
        return redirect(f"/applications/{application_id}/closing", flash=flash)
    if outcome.status == 404:
        raise _fail(outcome)
    return _closing_page(request, application_id, failed=outcome, posted=posted)


@router.get("/applications/{application_id}/closing")
async def closing_page(request: Request, application_id: str, _user: CloserDep):
    return _closing_page(request, application_id)


@router.post("/applications/{application_id}/closing/executed-terms/{credit_request_id}")
async def executed_terms(request: Request, application_id: str, credit_request_id: str, _user: CloserDep):
    posted = _posted(await request.form())
    terms = {name: posted.get(name, "") for name, _ in TERM_FIELDS}
    outcome = operate(
        request, "closing.record_executed_terms", path={"credit_request_id": credit_request_id}, body={"terms": terms}
    )
    return _closing_done(request, application_id, outcome, "The executed terms were recorded.", posted)


@router.post("/applications/{application_id}/closing/consummate")
async def consummate(request: Request, application_id: str, _user: CloserDep):
    posted = _posted(await request.form())
    outcome = operate(
        request,
        "closing.consummate",
        path={"application_id": application_id},
        body={"consummation_date": posted.get("consummation_date", "")},
    )
    return _closing_done(request, application_id, outcome, "The loans were consummated.", posted)


# ------------------------------------------------------------------------------------------------ disbursement


def _disbursement_page(
    request: Request,
    application_id: str,
    *,
    failed=None,
    posted: dict[str, str] | None = None,
):
    listing = operate(request, "disbursements.list", path={"application_id": application_id})
    if not listing.ok:
        raise _fail(listing)
    closing = _closing_data(request, application_id)
    context = _context(request, application_id, closing)
    known = context["known"]
    items = [
        {
            **item,
            "status_label": DISBURSEMENT_LABELS[item["state"]],
            "points": _points(request, item["blockers"], known),
        }
        for item in listing.data["items"]
    ]
    return render(
        request,
        "closing/disbursements.html",
        status_code=200 if failed is None else failed.status,
        error=None if failed is None else _error(request, failed, known),
        application_id=application_id,
        items=items,
        known=known,
        loans=[row for row in closing["loans"] if row["loan_id"]],
        status=context["status"],
        acts_open=context["status"] in DISBURSEMENT_STATES,
        posted=posted or {},
    )


def _disbursement_done(
    request: Request, application_id: str, outcome, flash: str, posted: dict[str, str] | None = None
):
    if outcome.ok:
        return redirect(f"/applications/{application_id}/disbursements", flash=flash)
    if outcome.status == 404:
        raise _fail(outcome)
    return _disbursement_page(request, application_id, failed=outcome, posted=posted)


@router.get("/applications/{application_id}/disbursements")
async def disbursements_page(request: Request, application_id: str, _user: FundingDep):
    return _disbursement_page(request, application_id)


@router.post("/applications/{application_id}/disbursements")
async def authorize(request: Request, application_id: str, _user: FundingDep):
    posted = _posted(await request.form())
    body = {"loan_id": posted.get("loan_id", ""), "amount": posted.get("amount", ""), "payee": posted.get("payee", "")}
    if posted.get("payee_verification"):
        body["payee_verification"] = posted["payee_verification"]
    outcome = operate(request, "disbursements.authorize", path={"application_id": application_id}, body=body)
    return _disbursement_done(request, application_id, outcome, "The disbursement was authorized.", posted)


@router.post("/applications/{application_id}/disbursements/{disbursement_id}/payee")
async def change_payee(request: Request, application_id: str, disbursement_id: str, _user: FundingDep):
    posted = _posted(await request.form())
    body = {key: posted.get(key, "") for key in ("payee", "payee_verification", "reason")}
    outcome = operate(request, "disbursements.change_payee", path={"disbursement_id": disbursement_id}, body=body)
    return _disbursement_done(request, application_id, outcome, "The payee was changed.", posted)


@router.post("/applications/{application_id}/disbursements/{disbursement_id}/release")
async def release(request: Request, application_id: str, disbursement_id: str, _user: FundingDep):
    outcome = operate(request, "disbursements.release", path={"disbursement_id": disbursement_id}, body={})
    return _disbursement_done(request, application_id, outcome, "The disbursement was released.")


# ------------------------------------------------------------------------------------------------ booking


def _booking_page(
    request: Request,
    application_id: str,
    *,
    failed=None,
    posted: dict[str, dict[str, str]] | None = None,
    class_posted: dict[str, str] | None = None,
):
    closing = _closing_data(request, application_id)
    context = _context(request, application_id, closing)
    known = context["known"]
    loans = []
    for term in closing["terms"]:
        loan = next((row for row in closing["loans"] if row["credit_request_id"] == term["credit_request_id"]), None)
        loan_id = loan["loan_id"] if loan else None
        blockers: list[dict] = []
        if loan_id and not term["booked"]:
            gate = operate(
                request,
                "gates.check",
                path={"application_id": application_id, "gate_id": "G-07"},
                query={"loan_id": loan_id},
            )
            blockers = gate.data["blockers"] if gate.ok else []
        entered = (posted or {}).get(loan_id or "", {})
        shown = entered or term["booked"] or term["executed"] or {}
        executed = term["executed"] or {}
        loans.append(
            {
                "loan_id": loan_id,
                "credit_request_id": term["credit_request_id"],
                "approved": term["approved"],
                "executed": term["executed"],
                "booked": term["booked"],
                "points": _points(request, blockers, known),
                "shown": shown,
                "differs": [
                    name
                    for name, _ in TERM_FIELDS
                    if entered and str(entered.get(name, "")) != str(executed.get(name, ""))
                ],
            }
        )
    return render(
        request,
        "closing/booking.html",
        status_code=200 if failed is None else failed.status,
        error=None if failed is None else _error(request, failed, known),
        application_id=application_id,
        status=context["status"],
        booking_open=context["status"] == BOOKING_STATE,
        known=known,
        loans=loans,
        term_fields=TERM_FIELDS,
        term_labels=TERM_LABELS,
        class_fields=CLASS_FIELDS,
        class_choices=CLASS_CHOICES,
        class_posted=class_posted or {},
        choices=_term_choices(request),
    )


@router.get("/applications/{application_id}/booking")
async def booking_page(request: Request, application_id: str, _user: UserDep):
    return _booking_page(request, application_id)


@router.post("/applications/{application_id}/booking/{loan_id}")
async def book(request: Request, application_id: str, loan_id: str, _user: UserDep):
    posted = _posted(await request.form())
    terms = {name: posted.get(f"term_{name}", "") for name, _ in TERM_FIELDS}
    classification: dict[str, Any] = {name: posted.get(name, "") for name, _ in CLASS_FIELDS}
    classification["gl_account_map"] = {"loan": posted.get("gl_loan", "")}
    outcome = operate(
        request, "loans.book", path={"loan_id": loan_id}, body={"booked_terms": terms, "classification": classification}
    )
    if outcome.ok:
        return redirect(f"/applications/{application_id}/booking", flash="The loan was booked.")
    if outcome.status == 404:
        raise _fail(outcome)
    return _booking_page(request, application_id, failed=outcome, posted={loan_id: terms}, class_posted=posted)


# ------------------------------------------------------------------------------------------------ the snapshot


def _snapshot_names(request: Request, content: dict) -> dict[str, str]:
    """The name of each subject of the stored record, by ID."""
    refs = {content["application_id"]: f"application:{content['application_id']}"}
    for item in content["credit_requests"]:
        refs[item["id"]] = f"credit_request:{item['id']}"
    for item in content["collateral"]:
        refs[item["collateral_id"]] = refs[item["link_id"]] = f"collateral:{item['collateral_id']}"
    for item in content["parties"]:
        refs[item["party"]["id"]] = refs[item["application_party"]["id"]] = f"party:{item['party']['id']}"
    found = _resolve(request, list(refs.values()))
    return {key: found[ref]["text"] for key, ref in refs.items() if ref in found}


@router.get("/applications/{application_id}/loans/{loan_id}/snapshot")
async def snapshot_page(request: Request, application_id: str, loan_id: str, _user: UserDep):
    outcome = operate(request, "loans.snapshot", path={"loan_id": loan_id})
    if not outcome.ok:
        raise _fail(outcome)
    content = outcome.data["content"]
    history = operate(request, "hvcre.reclassifications", path={"credit_request_id": content["credit_request_id"]})
    original_hvcre = next(
        (
            d
            for d in content.get("determinations", [])
            if d.get("rule_id") == "AR-19" and d.get("subject_id") == content["credit_request_id"]
        ),
        None,
    )
    return render(
        request,
        "closing/snapshot.html",
        application_id=application_id,
        loan_id=loan_id,
        snapshot=outcome.data,
        content=content,
        known=_snapshot_names(request, content),
        term_fields=TERM_FIELDS,
        hvcre_original=original_hvcre,
        hvcre_history=history.data["items"] if history.ok else [],
        hvcre_history_available=history.ok,
    )

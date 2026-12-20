"""Documented synthetic-lender D15 screen; not a Part 613 eligibility decision."""

import json
from datetime import date
from decimal import Decimal, InvalidOperation

from los.errors import FactError
from los.operations.registry import Call, operation
from los.services.facts import _escrow_document
from los.suite_data import read_los_setting
from los.workflow.events import events_of, record_event, register_event_type

WORKSHEET = "d15_aggregate_worksheet_recorded"
REVIEW = "d15_screen_review_recorded"
register_event_type(WORKSHEET, "D15 documented aggregate-credit worksheet")
register_event_type(REVIEW, "D15 independent limited screen review")


def _role(rt, actor):
    user = rt.conn.execute("SELECT roles FROM app_user WHERE user_id=?", (actor,)).fetchone()
    if not user or not {"underwriter", "compliance"}.intersection(json.loads(user["roles"])):
        raise FactError("An underwriter or compliance reviewer must record the D15 act.")


def _scope(rt, app, request):
    if not rt.conn.execute("SELECT 1 FROM credit_request WHERE id=? AND application_id=?", (request, app)).fetchone():
        raise FactError("Select a credit request on the application.")


def _money(value):
    try:
        if not isinstance(value, str):
            raise ValueError
        number = Decimal(value)
        if not number.is_finite() or number < 0 or number != number.quantize(Decimal("0.01")):
            raise ValueError
        return number
    except (InvalidOperation, ValueError):
        raise FactError("Give a nonnegative amount in exact cents.") from None


def _proceeds(rt, request):
    requested = rt.store.get("credit_request", request, "requested_amount")
    rows = rt.conn.execute(
        "SELECT id FROM purpose_allocation WHERE credit_request_id=? ORDER BY rowid", (request,)
    ).fetchall()
    if not requested or not rows:
        return None
    amounts = []
    versions = {"requested_amount": str(requested.fact_id)}
    for row in rows:
        amount = rt.store.get("purpose_allocation", row[0], "amount")
        kind = rt.store.get("purpose_allocation", row[0], "purpose_class")
        if (
            not amount
            or not kind
            or kind.value not in {"agricultural", "personal_family_household", "business_commercial"}
        ):
            return None
        if not isinstance(amount.value, Decimal) or not amount.value.is_finite() or amount.value < 0:
            return None
        amounts.append((amount.value, kind.value))
        versions[row[0]] = {"amount": str(amount.fact_id), "purpose_class": str(kind.fact_id)}
    total = sum((v for v, _ in amounts), Decimal(0))
    if total <= 0 or total != requested.value:
        return None
    farm = sum((v for v, kind in amounts if kind == "agricultural"), Decimal(0))
    return {"agricultural": str(farm), "total": str(total), "versions": versions}


def _policy(rt, day):
    expected = {
        "lender.d15.request_proceeds_screen": "more than 50 percent agricultural request allocated proceeds",
        "lender.d15.aggregate_credit_screen": "more than 50 percent agricultural documented aggregate credit",
        "lender.d15.borderline_review": "review exact 50 percent conflicting or missing evidence",
    }
    rows = [
        read_los_setting(rt.conn, key, day, unit="none", selector="event_date", value_type="text") for key in expected
    ]
    if any(row is None or row.value != expected[key] for key, row in zip(expected, rows, strict=True)):
        return None
    return {row.key: {"row_id": row.row_id, "bundle_id": row.bundle_id} for row in rows}


def _latest(rt, app, request, kind):
    matches = [e for e in events_of(rt, app, kind) if e.payload.get("request_id") == request]
    return max(matches, key=lambda e: e.event_id) if matches else None


def _disposition(state, reason):
    return {
        "state": state,
        "specialist_review_required": state != "screen_met",
        "specialist_review_completed": False,
        "reason": reason,
    }


def current_d15(rt, app, request):
    """Return the limited screen and a separate unresolved specialist-review disposition."""
    _scope(rt, app, request)
    sheet = _latest(rt, app, request, WORKSHEET)
    review = _latest(rt, app, request, REVIEW)
    if not sheet:
        return _disposition("held", "worksheet_missing")
    if not review or review.payload.get("worksheet_event_id") != sheet.event_id:
        return _disposition("held", "independent_screen_missing")
    try:
        doc = _escrow_document(rt, app, sheet.payload["document"]["document_id"], rt.clock.now())
        if doc != sheet.payload["document"]:
            return _disposition("held", "source_changed")
        if _proceeds(rt, request) != review.payload["proceeds"]:
            return _disposition("held", "request_evidence_changed")
        if _policy(rt, rt.clock.today()) != review.payload["policy"]:
            return _disposition("held", "policy_changed_or_unavailable")
    except (FactError, KeyError, TypeError):
        return _disposition("held", "source_unavailable")
    state = review.payload["state"]
    result = _disposition(
        state, review.payload.get("reason", "legacy_review_required" if state != "screen_met" else "screen_met")
    )
    return {**result, "worksheet_event_id": sheet.event_id, "review_event_id": review.event_id}


@operation(
    "d15.status",
    "GET",
    "/applications/{application_id}/credit-requests/{credit_request_id}/d15-status",
    summary="Read the limited D15 screen and required review",
    roles=("underwriter", "compliance", "examiner"),
)
def status(call: Call):
    return current_d15(call.rt, call.path["application_id"], call.path["credit_request_id"])


@operation(
    "d15.record_worksheet",
    "POST",
    "/applications/{application_id}/credit-requests/{credit_request_id}/d15-worksheet",
    summary="Record a dated D15 aggregate-credit worksheet",
    roles=("underwriter", "compliance"),
    body={"evidence": "Object"},
)
def record_worksheet(call: Call):
    rt, app, request = call.rt, call.path["application_id"], call.path["credit_request_id"]
    actor, value = call.user["user_id"], call.body["evidence"]
    _scope(rt, app, request)
    _role(rt, actor)
    if not isinstance(value, dict) or set(value) != {"document_id", "as_of_date", "complete", "agricultural", "total"}:
        raise FactError("Give the worksheet date, source, completeness and amounts.")
    if type(value["complete"]) is not bool:
        raise FactError("State whether the worksheet is complete.")
    try:
        day = date.fromisoformat(value["as_of_date"])
    except (TypeError, ValueError):
        raise FactError("Give the worksheet date.") from None
    doc = _escrow_document(rt, app, value["document_id"], rt.clock.now())
    if day > rt.clock.today() or day.isoformat() != doc["source_date"]:
        raise FactError("The worksheet date must match its source document.")
    farm, total = value["agricultural"], value["total"]
    if farm is None or total is None:
        if value["complete"] or farm is not None or total is not None:
            raise FactError("Complete worksheets need both amounts; missing amounts must remain unknown.")
    else:
        farm, total = _money(farm), _money(total)
        if total <= 0 or farm > total:
            raise FactError("The agricultural amount must not exceed a positive total.")
        farm, total = str(farm), str(total)
    event = record_event(
        rt,
        app,
        WORKSHEET,
        by=actor,
        evidence=[value["document_id"]],
        payload={
            "request_id": request,
            "as_of_date": day.isoformat(),
            "complete": value["complete"],
            "agricultural": farm,
            "total": total,
            "document": doc,
        },
    )
    return {"worksheet_event_id": event.event_id}


@operation(
    "d15.review_screen",
    "POST",
    "/applications/{application_id}/credit-requests/{credit_request_id}/d15-review",
    summary="Record an independent D15 limited screen",
    roles=("underwriter", "compliance"),
    body={"judgment": "Text"},
)
def review_screen(call: Call):
    rt, app, request = call.rt, call.path["application_id"], call.path["credit_request_id"]
    actor = call.user["user_id"]
    _scope(rt, app, request)
    _role(rt, actor)
    sheet = _latest(rt, app, request, WORKSHEET)
    if not sheet or sheet.recorded_by == actor:
        raise FactError("A different authorized reviewer must review the current worksheet.")
    doc = _escrow_document(rt, app, sheet.payload["document"]["document_id"], rt.clock.now())
    if doc != sheet.payload["document"]:
        raise FactError("The source document changed; record a corrected worksheet.")
    judgment = call.body.get("judgment")
    if judgment not in ("supported", "uncertain"):
        raise FactError("Record an independent supported or uncertain judgment.")
    proceeds = _proceeds(rt, request)
    policy = _policy(rt, rt.clock.today())
    state, reason = "held", "evidence_missing"
    if policy is None:
        reason = "policy_unavailable"
    elif sheet.payload["complete"] and proceeds is not None:
        farm, total = Decimal(sheet.payload["agricultural"]), Decimal(sheet.payload["total"])
        pfarm, ptotal = Decimal(proceeds["agricultural"]), Decimal(proceeds["total"])
        aggregate_cmp, proceeds_cmp = farm * 2 - total, pfarm * 2 - ptotal
        if judgment == "uncertain":
            state, reason = "specialist_review", "independent_judgment_uncertain"
        elif not aggregate_cmp or not proceeds_cmp:
            state, reason = "specialist_review", "exactly_half"
        elif (aggregate_cmp > 0) != (proceeds_cmp > 0):
            state, reason = "held", "conflicting_measures"
        elif aggregate_cmp > 0 and proceeds_cmp > 0:
            state, reason = "screen_met", "screen_met"
        else:
            state, reason = "specialist_review", "both_below_half"
    event = record_event(
        rt,
        app,
        REVIEW,
        by=actor,
        payload={
            "request_id": request,
            "worksheet_event_id": sheet.event_id,
            "proceeds": proceeds,
            "policy": policy,
            "judgment": judgment,
            "state": state,
            "reason": reason,
        },
    )
    return {**_disposition(state, reason), "review_event_id": event.event_id}

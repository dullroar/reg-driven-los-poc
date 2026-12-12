"""The data that the notices N-02, N-04 to N-13 print.

Specification Part II section 8. N-12 and N-13 are not IDs of the specification yet (issue file
`d06-score-notices`). Each function reads facts, determinations and parameters, and returns the
dictionary that `render` needs. A value that the notice prints and that is not on file is an error
(`FactError`); no notice goes out with a blank. N-01 and N-03 are in `render.py`.

Every function has the form `<id>_data(rt, application_id, credit_request_id=None) -> dict`. When no credit
request is named, the application must have exactly one. N-02 is about the whole application: `n02_data`
takes the send time and no credit request.
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any
from zoneinfo import ZoneInfo

from los.calendars import add_days
from los.clock import INSTITUTION_ZONE
from los.deadlines import conditions as _conditions  # noqa: F401  (registers the event that N-12 and N-13 record)
from los.errors import ControlError, FactError
from los.notices.render import FREE_REPORT_DAYS, _fact, _fictional, _param, _ranked_reasons, incomplete_notice_data
from los.notices.send import recipients_of
from los.rules.ar16_flood import latest_determination_id
from los.rules.determinations import current, effective_outcome
from los.runtime import Runtime
from los.spec import implements
from los.workflow.events import Event, events_of, last_event
from los.workflow.states import status_of

SUMMARY_LINE = "Summary for the demonstration. This is not the regulatory form."
_NOT_RECORDED = "not yet recorded"
# The reason that `intake.mark_incomplete` writes on the state change: this prefix, then the items.
_MISSING_PREFIX = "Missing items: "
# The AR-18 outcome that each of the two notices needs.
_PRICING_NOTICE_OUTCOMES = {"N-12": "notice_required", "N-13": "score_disclosure_exception"}
# 12 CFR 1022.73(a)(1)(ix)(D): four key factors, or five when one of them is the number of inquiries. The
# regulation sets the numbers, so they are not parameters.
_KEY_FACTOR_LIMIT = 4
_KEY_FACTOR_LIMIT_WITH_INQUIRIES = 5
# 12 CFR 1022.74(d)(1)(ii)(E): six bars or more. The shares are invented, because the credit bureau is
# fictional. They go from the lowest band of the score range to the highest band, in percent.
_SCORE_SHARES = (4, 9, 15, 22, 31, 19)


# -- N-02 --------------------------------------------------------------------------------------------


@implements("N-02", "DL-09a")
def n02_data(rt: Runtime, application_id: str, sent_at: datetime | None = None) -> dict[str, Any]:
    """Build the data of N-02 for an `incomplete` application.

    The items come from the latest change to `incomplete`. `respond_by` is the last day of the cure period, counted
    from the day of the send (the same count as DL-09a). Raise `ControlError` when the application is not
    `incomplete`.
    """
    if status_of(rt, application_id) != "incomplete":
        raise ControlError(
            f"The application '{application_id}' is not incomplete. N-02 does not apply.", spec_ids=("N-02",)
        )
    marked = last_event(rt, application_id, "state_changed")
    reason = str(marked.payload.get("reason", "")) if marked is not None else ""
    items = reason.removeprefix(_MISSING_PREFIX).split("; ") if reason.startswith(_MISSING_PREFIX) else []
    data = incomplete_notice_data(rt, items)
    sent_day = (sent_at or rt.clock.now()).astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
    data["respond_by"] = add_days(sent_day, int(data["cure_days"]), "CD", rt.calendars)
    return data


# -- readers -----------------------------------------------------------------------------------------


def _children(rt: Runtime, table: str, column: str, parent_id: str) -> list[str]:
    rows = rt.conn.execute(f'SELECT id FROM "{table}" WHERE "{column}" = ? ORDER BY id', (parent_id,)).fetchall()
    return [row["id"] for row in rows]


def _label(rt: Runtime, code_set: str, code: Any) -> str:
    """Return the label of a code. A code set or a code that the catalog lacks gives the code as text."""
    try:
        for value in rt.catalog.codes(code_set):
            if value.code == code:
                return value.label
    except KeyError:
        pass
    return str(code)


def _optional(rt: Runtime, entity: str, entity_id: str, attribute: str) -> Any:
    fact = rt.store.get(entity, entity_id, attribute)
    return None if fact is None or fact.value == "Unknown" else fact.value


def _credit_request(rt: Runtime, application_id: str, credit_request_id: str | None) -> str:
    requests = _children(rt, "credit_request", "application_id", application_id)
    if credit_request_id is not None:
        if credit_request_id not in requests:
            raise FactError(f"The credit request '{credit_request_id}' is not in the application '{application_id}'.")
        return credit_request_id
    if len(requests) != 1:
        raise FactError(
            f"The application '{application_id}' has {len(requests)} credit requests. Name the credit request."
        )
    return requests[0]


def _pricing_terms(rt: Runtime, credit_request_id: str) -> str:
    """Return the pricing terms with the latest rate set date (the same reading as AR-05)."""
    rows = _children(rt, "pricing_terms", "credit_request_id", credit_request_id)
    if not rows:
        raise FactError(f"The credit request '{credit_request_id}' has no pricing terms on file.")
    dated = [(_optional(rt, "pricing_terms", row, "rate_set_date"), row) for row in rows]
    return max(dated, key=lambda item: (item[0] is not None, str(item[0] or ""), item[1]))[1]


def _collaterals(rt: Runtime, credit_request_id: str) -> list[str]:
    links = _children(rt, "collateral_link", "credit_request_id", credit_request_id)
    found = []
    for link in links:
        row = rt.conn.execute("SELECT collateral_id FROM collateral_link WHERE id = ?", (link,)).fetchone()
        if row["collateral_id"] not in found:
            found.append(row["collateral_id"])
    return found


def _place(rt: Runtime, collateral_id: str) -> str:
    address = _optional(rt, "collateral", collateral_id, "address")
    state = _optional(rt, "collateral", collateral_id, "state")
    county = _optional(rt, "collateral", collateral_id, "county_fips")
    parts: list[str] = []
    if isinstance(address, dict):
        parts.extend(str(part) for part in address.values() if part)
    elif address:
        parts.append(str(address))
    if state:
        parts.append(str(state))
    if county:
        parts.append(f"county code {county}")
    if not parts:
        raise FactError(f"The notice needs the address or the location of the collateral '{collateral_id}'.")
    return ", ".join(parts)


def _money(value: Decimal) -> str:
    return f"{Decimal(value):,.2f}"


def _current_flood_forms(rt: Runtime, collateral_id: str) -> list[tuple[str | None, str]]:
    """Current form for each identified structure, with the unambiguous legacy single-structure fallback."""
    recorded = _children(rt, "structure", "collateral_id", collateral_id)
    structures = [
        structure for structure in recorded if _optional(rt, "structure", structure, "structure_kind") != "other"
    ]
    if recorded and not structures:
        return []  # An explicit nonbuilding row is not an unscoped legacy building.
    forms: dict[str | None, list[tuple[str, Any]]] = {}
    for form in _children(rt, "flood_determination", "collateral_id", collateral_id):
        structure = _optional(rt, "flood_determination", form, "structure_id")
        day = _optional(rt, "flood_determination", form, "determination_date")
        forms.setdefault(structure, []).append((form, day))
    current_forms: list[tuple[str | None, str]] = []
    for structure in structures or [None]:
        assigned = forms.get(structure, [])
        if not assigned and len(structures) == 1:
            assigned = forms.get(None, [])
        if len(assigned) > 1 and any(not isinstance(day, date) for _, day in assigned):
            raise FactError("The flood notice needs dates to choose the current flood determination for each building.")
        if found := latest_determination_id(assigned):
            current_forms.append((structure, found))
    return current_forms


def _borrower_name(rt: Runtime, application_id: str) -> str:
    party_id = recipients_of(rt, application_id)[0]
    return str(_fact(rt, "party", party_id, "legal_name"))


# -- N-04 --------------------------------------------------------------------------------------------

_OPTION_RIGHTS = (
    "You may ask us in writing to explain any term of this option before you accept it.",
    "You may decline this option and choose another option in this disclosure.",
)


def _adjustable_terms(rt: Runtime, terms_id: str) -> dict[str, Any]:
    """The content of 12 CFR 617.7130(b): when, how much, how often, the limits and the factors."""
    external = _fact(rt, "pricing_terms", terms_id, "externally_published_index")
    return {
        "index": _label(rt, "pricing_terms.index_name", _fact(rt, "pricing_terms", terms_id, "index_name")),
        "margin": _fact(rt, "pricing_terms", terms_id, "margin"),
        "first_adjust_date": _fact(rt, "pricing_terms", terms_id, "first_adjust_date").isoformat(),
        "frequency": _label(
            rt, "pricing_terms.adjust_frequency", _fact(rt, "pricing_terms", terms_id, "adjust_frequency")
        ),
        "periodic_cap": _fact(rt, "pricing_terms", terms_id, "periodic_cap"),
        "lifetime_cap": _fact(rt, "pricing_terms", terms_id, "lifetime_cap"),
        "floor": _optional(rt, "pricing_terms", terms_id, "floor"),
        "factors": _fact(rt, "pricing_terms", terms_id, "adjustment_factors"),
        "external_index": bool(external),
    }


@implements("N-04")
def n04_data(rt: Runtime, application_id: str, credit_request_id: str | None = None) -> dict[str, Any]:
    """Build the data of N-04, the FCA initial disclosure, for one credit request."""
    request_id = _credit_request(rt, application_id, credit_request_id)
    if effective_outcome(rt.conn, "AR-09", request_id) == "not_required":
        raise ControlError("The FCA disclosure does not apply to this credit request.", spec_ids=("AR-09",))
    terms_id = _pricing_terms(rt, request_id)
    rate_type = _fact(rt, "pricing_terms", terms_id, "rate_type")
    from los.services.pricing import assess_current_eir

    assessment = assess_current_eir(rt, request_id)
    group_id = assessment.group.group_id
    if group_id and assessment.terms_id != terms_id:
        raise ControlError("The current pricing terms need review.", spec_ids=("N-04",))
    if group_id:
        if assessment.status != "current" or assessment.eir is None or not assessment.fingerprint:
            raise ControlError(assessment.reason or "The shared closing costs need review.", spec_ids=("N-04",))
        stock = [
            {
                "stock_class": _label(
                    rt, "stock_purchase.stock_class", _fact(rt, "stock_purchase", item.source_id, "stock_class")
                ),
                "amount": item.amount,
                "included_in_eir": True,
            }
            for item in assessment.local_stock
        ]
        charges = [
            {
                "fee_type": _label(rt, "fee.fee_type", _fact(rt, "fee", item.source_id, "fee_type")),
                "amount": item.amount,
            }
            for item in assessment.local_origination
        ]
        stock.extend(
            {"stock_class": "Shared required stock", "amount": item.amount, "included_in_eir": True}
            for item in assessment.shared_stock
        )
        charges.extend(
            {"fee_type": "Shared origination charge", "amount": item.amount} for item in assessment.shared_origination
        )
    else:
        stock = [
            {
                "stock_class": _label(
                    rt, "stock_purchase.stock_class", _fact(rt, "stock_purchase", stock_id, "stock_class")
                ),
                "amount": _fact(rt, "stock_purchase", stock_id, "amount"),
                "included_in_eir": bool(_fact(rt, "stock_purchase", stock_id, "included_in_eir")),
            }
            for stock_id in _children(rt, "stock_purchase", "credit_request_id", request_id)
        ]
        charges = [
            {
                "fee_type": _label(rt, "fee.fee_type", _fact(rt, "fee", fee_id, "fee_type")),
                "amount": _fact(rt, "fee", fee_id, "amount"),
            }
            for fee_id in _children(rt, "fee", "credit_request_id", request_id)
            if _fact(rt, "fee", fee_id, "origination_charge_for_eir")
        ]

    options = []
    for option_id in _children(rt, "credit_request", "application_id", application_id):
        prepayment = _optional(rt, "credit_request", option_id, "prepayment_terms")
        options.append(
            {
                "name": _label(rt, "credit_request.product_id", _fact(rt, "credit_request", option_id, "product_id")),
                "amount": _fact(rt, "credit_request", option_id, "requested_amount"),
                "term_months": _fact(rt, "credit_request", option_id, "term_months"),
                "payment_frequency": _label(
                    rt, "credit_request.payment_frequency", _fact(rt, "credit_request", option_id, "payment_frequency")
                ),
                "prepayment": prepayment or "No prepayment penalty is on file for this option.",
                "rights": list(_OPTION_RIGHTS),
            }
        )
    return {
        "creditor_name": _param(rt, "institution_name"),
        "credit_request_id": request_id,
        "closing_group_id": group_id,
        "eir_fingerprint": assessment.fingerprint if group_id else None,
        "note_rate": _fact(rt, "pricing_terms", terms_id, "note_rate"),
        "eir": assessment.eir if group_id else _fact(rt, "pricing_terms", terms_id, "eir"),
        "stock": stock,
        "stock_total": sum((item["amount"] for item in stock), Decimal("0")),
        "stock_in_eir_total": sum((item["amount"] for item in stock if item["included_in_eir"]), Decimal("0")),
        "charges": charges,
        "charges_total": sum((item["amount"] for item in charges), Decimal("0")),
        "options": options,
        "adjustable": None if rate_type == "fixed" else _adjustable_terms(rt, terms_id),
    }


# -- N-05, N-10 --------------------------------------------------------------------------------------


@implements("N-05")
def n05_data(rt: Runtime, application_id: str, credit_request_id: str | None = None) -> dict[str, Any]:
    """Build the data of N-05. The notice applies when the institution offers differential rates."""
    if _param(rt, "offers_differential_rates") is not True:
        raise ControlError(
            "The institution does not offer differential rates. N-05 does not apply.", spec_ids=("N-05",)
        )
    return {"creditor_name": _param(rt, "institution_name")}


@implements("N-10")
def n10_data(rt: Runtime, application_id: str, credit_request_id: str | None = None) -> dict[str, Any]:
    """Build the data of N-10. The notice holds no monitoring information (it is restricted data)."""
    return {"creditor_name": _param(rt, "institution_name")}


# -- N-06, N-07 --------------------------------------------------------------------------------------


@implements("N-06")
def n06_data(rt: Runtime, application_id: str, credit_request_id: str | None = None) -> dict[str, Any]:
    """Build N-06 from the current forms of the request's buildings in a special flood hazard area."""
    request_id = _credit_request(rt, application_id, credit_request_id)
    buildings: list[dict[str, Any]] = []
    for collateral_id in _collaterals(rt, request_id):
        for structure_id, form in _current_flood_forms(rt, collateral_id):
            if _optional(rt, "flood_determination", form, "in_sfha") != "Y":
                continue
            participates = _fact(rt, "flood_determination", form, "community_participates")
            if participates not in ("Y", "N"):
                raise FactError("The flood notice needs to know if the community takes part in the NFIP.")
            buildings.append(
                {
                    "property": _place(rt, collateral_id),
                    "collateral_id": collateral_id,
                    "structure_id": structure_id,
                    "determination_id": form,
                    "flood_zone": _label(
                        rt, "flood_determination.flood_zone", _fact(rt, "flood_determination", form, "flood_zone")
                    ),
                    "community_participates": participates == "Y",
                }
            )
    if not buildings:
        raise ControlError(
            "No collateral of the credit request is in a special flood hazard area. The flood notice does not apply.",
            spec_ids=("N-06", "N-07"),
        )
    return {
        "creditor_name": _param(rt, "institution_name"),
        "credit_request_id": request_id,
        "flood_buildings": buildings,
        # Preserve the one-building draft fields for callers that already display them.
        **{key: buildings[0][key] for key in ("property", "flood_zone", "community_participates")},
    }


@implements("N-07")
def n07_data(rt: Runtime, application_id: str, credit_request_id: str | None = None) -> dict[str, Any]:
    """Build the current or conditional escrow notice for one credit request."""
    from los.rules.flood_escrow_projection import request_escrow

    request_id = _credit_request(rt, application_id, credit_request_id)
    projection = request_escrow(rt, request_id)
    if projection.notice_required == "Unknown":
        raise ControlError("Review whether the flood escrow notice applies.", spec_ids=("N-07", "AR-16"))
    if projection.notice_required is not True:
        raise ControlError("AR-16 does not require a flood escrow. N-07 does not apply.", spec_ids=("N-07", "AR-16"))
    if not (projection.required_collateral_ids or projection.conditional_collateral_ids):
        raise ControlError("Review the property and basis of the flood escrow notice.", spec_ids=("N-07", "AR-16"))
    return {
        "creditor_name": _param(rt, "institution_name"),
        "credit_request_id": request_id,
        "escrow_collateral_ids": list(projection.collateral_ids),
        "property": "; ".join(_place(rt, collateral_id) for collateral_id in projection.collateral_ids),
        "required_properties": [_place(rt, item) for item in projection.required_collateral_ids],
        "conditional_properties": [_place(rt, item) for item in projection.conditional_collateral_ids],
        "notice_conditional": projection.notice_conditional,
    }


# -- N-08 --------------------------------------------------------------------------------------------


def _summary(rt: Runtime, application_id: str, credit_request_id: str | None) -> dict[str, Any]:
    request_id = _credit_request(rt, application_id, credit_request_id)
    terms_id = _pricing_terms(rt, request_id)
    fees = []
    tolerance_charges = []
    for fee_id in _children(rt, "fee", "credit_request_id", request_id):
        tolerance_charges.append(
            {
                "fee_id": fee_id,
                "amount": _fact(rt, "fee", fee_id, "amount"),
                "bucket": _optional(rt, "fee", fee_id, "tolerance_bucket"),
            }
        )
        fees.append(
            {
                "fee_type": _label(rt, "fee.fee_type", _fact(rt, "fee", fee_id, "fee_type")),
                "amount": _fact(rt, "fee", fee_id, "amount"),
                "bucket": _label(rt, "fee.tolerance_bucket", _fact(rt, "fee", fee_id, "tolerance_bucket")),
            }
        )
    return {
        "summary_line": SUMMARY_LINE,
        "creditor_name": _param(rt, "institution_name"),
        "loan_amount": _fact(rt, "credit_request", request_id, "requested_amount"),
        "term_months": _fact(rt, "credit_request", request_id, "term_months"),
        "note_rate": _fact(rt, "pricing_terms", terms_id, "note_rate"),
        "apr": _optional(rt, "pricing_terms", terms_id, "apr") or _NOT_RECORDED,
        "payment_frequency": _label(
            rt, "credit_request.payment_frequency", _fact(rt, "credit_request", request_id, "payment_frequency")
        ),
        "fees": fees,
        "credit_request_id": request_id,
        "tolerance_charges": tolerance_charges,
        "fees_total": sum((item["amount"] for item in fees), Decimal("0")),
        "first_payment_date": _fact(rt, "credit_request", request_id, "first_payment_date").isoformat(),
        "maturity_date": _fact(rt, "credit_request", request_id, "maturity_date").isoformat(),
        "request_id": request_id,
    }


@implements("N-08")
def n08_le_data(
    rt: Runtime, application_id: str, credit_request_id: str | None = None, *, as_of: datetime | None = None
) -> dict[str, Any]:
    """Build a supported structured Loan Estimate or name the missing evidence."""
    from los.notices.loan_estimate import loan_estimate_document

    request_id = _credit_request(rt, application_id, credit_request_id)
    return loan_estimate_document(rt, application_id, request_id, as_of=as_of)


@implements("N-08")
def n08_cd_data(
    rt: Runtime, application_id: str, credit_request_id: str | None = None, *, as_of: datetime | None = None
) -> dict[str, Any]:
    """Build structured content when actual settlement evidence supports it."""
    data = _summary(rt, application_id, credit_request_id)
    request_id = data.pop("request_id")
    from los.services.tolerance import preview

    tolerance = preview(rt, application_id, request_id, at=as_of)
    data["tolerance_refund"] = str(tolerance.refund) if tolerance is not None else "review needed"
    data["tolerance_excess"] = str(tolerance.total_excess) if tolerance is not None else "review needed"
    data["tolerance_already_cured"] = (
        str(tolerance.total_excess - tolerance.refund) if tolerance is not None else "review needed"
    )
    data["tolerance_basis"] = (
        "locked at consummation"
        if events_of(rt, application_id, "EV-16")
        else "provisional, subject to actual consummation and settlement dates"
    )
    consummated = _NOT_RECORDED
    for loan_id in _children(rt, "loan", "credit_request_id", request_id):
        found = _optional(rt, "loan", loan_id, "consummated_at")
        if found is not None:
            consummated = found.isoformat()
    data["consummation_date"] = consummated
    from los.operations.closing_disclosure_evidence import EVIDENCE

    when = as_of or rt.clock.now()
    if any(
        event.payload.get("credit_request_id") == request_id and event.occurred_at <= when and event.recorded_at <= when
        for event in events_of(rt, application_id, EVIDENCE)
    ):
        from los.notices.closing_disclosure import settlement_comparison

        comparison = settlement_comparison(rt, application_id, request_id, as_of=when, tolerance=tolerance)
        data.update(comparison)
        data["loan_amount"] = Decimal(comparison["settlement"]["loan_amount"])
        if "settlement_charges" in comparison:
            actual = {line["fee_id"]: line["amount"] for line in comparison["settlement_charges"]}
            for fee, charge in zip(data["fees"], data["tolerance_charges"], strict=True):
                if charge["fee_id"] not in actual:
                    raise FactError("Closing Disclosure: the final charge inventory needs review.")
                fee["amount"] = charge["amount"] = actual[charge["fee_id"]]
            data["fees_total"] = sum((fee["amount"] for fee in data["fees"]), Decimal(0))
        if "product" in comparison["settlement"]:
            from los.notices.corrected_closing_disclosure import current_dated_wait_snapshot

            data["cd_wait_evidence"] = current_dated_wait_snapshot(
                rt, request_id, comparison["settlement"], comparison["settlement_charges"], as_of=when
            )
            if "closing_disclosure" in data:
                data["closing_disclosure"]["loan_calculations"] = data["cd_wait_evidence"]["loan_calculations"]
    return data


# -- N-12, N-13 --------------------------------------------------------------------------------------


@implements("AR-18")
def _used_for_pricing(
    rt: Runtime, application_id: str, credit_request_id: str | None, notice_id: str
) -> tuple[str, str]:
    """Return `(report_id, score_id)` of the pricing, when AR-18 says that this notice is the one to give.

    A missing or `indeterminate` determination refuses the notice (DT-1).
    """
    request_id = _credit_request(rt, application_id, credit_request_id)
    outcome = effective_outcome(rt.conn, "AR-18", request_id)
    needed = _PRICING_NOTICE_OUTCOMES[notice_id]
    if outcome != needed:
        raise ControlError(
            f"{notice_id} does not apply: it needs the AR-18 outcome '{needed}', and the outcome is "
            f"'{outcome or 'not determined'}'.",
            spec_ids=("AR-18", "DL-30"),
        )
    terms_id = _pricing_terms(rt, request_id)
    report_id = str(_fact(rt, "pricing_terms", terms_id, "used_credit_report_id"))
    determination = current(rt.conn, "AR-18", request_id)
    read = determination.details.get("credit_report_ids") if determination else None
    if read and report_id not in read:
        raise ControlError(
            "The AR-18 determination does not read the credit report that the pricing terms name.",
            spec_ids=("AR-18", "DT-1"),
        )
    score_id = str(_fact(rt, "pricing_terms", terms_id, "used_credit_score_id"))
    if score_id not in _children(rt, "credit_score", "credit_report_id", report_id):
        raise FactError(f"The credit score '{score_id}' is not a score of the credit report '{report_id}'.")
    return report_id, score_id


def _report_party(rt: Runtime, report_id: str) -> str:
    row = rt.conn.execute("SELECT party_id FROM credit_report WHERE id = ?", (report_id,)).fetchone()
    return str(row["party_id"])


def score_notice_recipient(
    rt: Runtime, application_id: str, notice_id: str, credit_request_id: str | None = None
) -> str:
    """The party who gets N-12 or N-13: the person whose credit score the notice prints.

    No other party gets a copy, because the notice holds the credit score of this person.
    """
    report_id, _score_id = _used_for_pricing(rt, application_id, credit_request_id, notice_id)
    return _report_party(rt, report_id)


def _agency(rt: Runtime, report_id: str) -> dict[str, str]:
    return {
        "name": _fictional(_fact(rt, "credit_report", report_id, "cra_name")),
        "address": str(_fact(rt, "credit_report", report_id, "cra_address")),
        "phone": str(_fact(rt, "credit_report", report_id, "cra_phone")),
    }


def _key_factors(raw: Any) -> list[str]:
    """The factors to print, in the order of the bureau, within the limit of the regulation."""
    factors = [str(item) for item in (raw if isinstance(raw, list) else [raw])]
    inquiries = next((item for item in factors if "inquir" in item.lower()), None)
    if inquiries is None:
        return factors[:_KEY_FACTOR_LIMIT]
    chosen = factors[:_KEY_FACTOR_LIMIT_WITH_INQUIRIES]
    return chosen if inquiries in chosen else [*factors[:_KEY_FACTOR_LIMIT], inquiries]


def _score(rt: Runtime, report_id: str, score_id: str) -> dict[str, Any]:
    return {
        "person": _fact(rt, "party", _report_party(rt, report_id), "legal_name"),
        "score": _fact(rt, "credit_score", score_id, "score"),
        "range_low": _fact(rt, "credit_score", score_id, "range_low"),
        "range_high": _fact(rt, "credit_score", score_id, "range_high"),
        "score_date": _fact(rt, "credit_score", score_id, "score_date").isoformat(),
        "source": _agency(rt, report_id)["name"],
        "key_factors": _key_factors(_fact(rt, "credit_score", score_id, "key_factors")),
    }


def _score_bars(score: dict[str, Any]) -> list[dict[str, Any]]:
    """The score range in equal bands, with the share of consumers in each band."""
    low, high, value = int(score["range_low"]), int(score["range_high"]), int(score["score"])
    width, count = high - low + 1, len(_SCORE_SHARES)
    bars = []
    for index, share in enumerate(_SCORE_SHARES):
        start = low + width * index // count
        end = low + width * (index + 1) // count - 1
        bars.append(
            {"low": start, "high": end, "share": share, "bar": "#" * (share // 2), "yours": start <= value <= end}
        )
    return bars


def _joint_address(rt: Runtime, parties: list[str]) -> dict[str, str]:
    addresses = []
    for party_id in parties:
        candidates = []
        for address_id in _children(rt, "address", "party_id", party_id):
            if _optional(rt, "address", address_id, "address_type") not in {"mailing", "residence"}:
                continue
            values = {
                key: _optional(rt, "address", address_id, key)
                for key in ("line1", "line2", "city", "state", "postal_code")
            }
            if all(
                isinstance(values[key], str) and values[key].strip()
                for key in ("line1", "city", "state", "postal_code")
            ):
                candidates.append(
                    {key: (value.strip() if isinstance(value, str) else "") for key, value in values.items()}
                )
        if len(candidates) != 1:
            raise ControlError(
                "Review the complete mailing or residence address of each recipient.", spec_ids=("DL-30",)
            )
        addresses.append(candidates[0])
    if addresses[0] != addresses[1]:
        raise ControlError("A joint score-free notice needs the same address for both recipients.", spec_ids=("DL-30",))
    return addresses[0]


@implements("AR-18", "DL-30")
def score_notice_data(
    rt: Runtime, application_id: str, notice_id: str, credit_request_id: str, recipient_party_ids: list[str]
) -> dict[str, Any]:
    """Build a notice from explicit recipient-scoped score notice evidence."""
    from los.services.score_notice_basis import resolve

    parties = list(recipient_party_ids)
    if notice_id not in {"N-12", "N-13"} or len(parties) not in {1, 2} or len(set(parties)) != len(parties):
        raise FactError("Name one recipient, or two distinct recipients for a joint N-12 notice.")
    bases = [resolve(rt, application_id, credit_request_id, party) for party in parties]
    allowed = {"n12_score", "n12_no_score"} if notice_id == "N-12" else {"n13_d", "n13_f"}
    if any(basis.route not in allowed or basis.evidence_event_id is None for basis in bases):
        raise ControlError("Review the score notice basis for each recipient.", spec_ids=("AR-18", "DL-30"))
    if len(parties) == 2 and (notice_id != "N-12" or any(basis.route != "n12_no_score" for basis in bases)):
        raise ControlError("Only a score-free N-12 notice can be addressed jointly.", spec_ids=("DL-30",))
    names = [str(_fact(rt, "party", party, "legal_name")).strip() for party in parties]
    if any(not name or name == "Unknown" for name in names):
        raise FactError("Each notice recipient needs a legal name.")
    route = bases[0].route
    data: dict[str, Any] = {
        "creditor_name": _param(rt, "institution_name"),
        "addressees": names,
        "score_notice_route": route,
        "section_609g_combined": route == "n13_d",
        "scores": [],
    }
    if len(parties) == 2:
        data["shared_address"] = _joint_address(rt, parties)
        data["score_notice_basis_ids"] = {
            party: basis.evidence_event_id for party, basis in zip(parties, bases, strict=True)
        }
    else:
        data["score_notice_basis_id"] = bases[0].evidence_event_id
    if notice_id == "N-12":
        data["free_report_days"] = FREE_REPORT_DAYS
        report_ids = [basis.report_id for basis in bases]
        report_ids.extend(_recipient_decision_reports(rt, application_id, parties))
        agencies = [_agency(rt, report_id) for report_id in dict.fromkeys(report_ids)]
        data["agencies"] = list({agency["name"]: agency for agency in agencies}.values())
    if route in {"n12_score", "n13_d"}:
        basis = bases[0]
        score = _score(rt, basis.report_id, basis.score_id)
        score["source"] = _fictional(basis.provider)
        data["scores"] = [score]
        if route == "n13_d":
            data.update(score=score, agency=_agency(rt, basis.report_id), bars=_score_bars(score))
    if route == "n13_f":
        data["regular_agency"] = _fictional(bases[0].evidence["regular_agency"])
    return data


def _recipient_decision_reports(rt: Runtime, application_id: str, parties: list[str]) -> list[str]:
    """Find decision-used reports of these recipients, including the AR-17 union."""
    rows = rt.conn.execute("SELECT id FROM credit_decision WHERE application_id = ?", (application_id,)).fetchall()
    ids = [row["id"] for row in rows]
    if len(ids) > 1:
        times = {item: _optional(rt, "credit_decision", item, "decided_at") for item in ids}
        if not all(times.values()):
            raise ControlError("Review which credit decision is current.", spec_ids=("AR-18", "DL-30"))
        latest = max(times.values())
        ids = [item for item in ids if times[item] == latest]
    if len(ids) > 1:
        raise ControlError("Review which credit decision is current.", spec_ids=("AR-18", "DL-30"))
    reports = []
    if ids:
        used = _optional(rt, "credit_decision", ids[0], "credit_reports_used") or []
        reports.extend(item["credit_report_id"] for item in used if item.get("report_use_named", True))
    ar17 = current(rt.conn, "AR-17", application_id)
    if ar17 and ar17.details.get("credit_report_ids"):
        if not ids or ar17.details.get("decision_ids") != ids:
            raise ControlError("Review the decision used for the consumer report determination.", spec_ids=("AR-17",))
        reports.extend(ar17.details["credit_report_ids"])
    selected = []
    for report_id in dict.fromkeys(reports):
        row = rt.conn.execute("SELECT party_id FROM credit_report WHERE id = ?", (report_id,)).fetchone()
        if row is None:
            raise ControlError("Review the owner of a report used in the decision.", spec_ids=("AR-17",))
        if row["party_id"] in parties:
            selected.append(report_id)
    return selected


def _decision_report_ids(rt: Runtime, application_id: str) -> list[str]:
    """The credit reports that the latest credit decision names."""
    row = rt.conn.execute(
        "SELECT id FROM credit_decision WHERE application_id = ? ORDER BY created_at DESC, rowid DESC LIMIT 1",
        (application_id,),
    ).fetchone()
    used = _optional(rt, "credit_decision", row["id"], "credit_reports_used") if row else None
    return [item["credit_report_id"] for item in used or []]


@implements("DL-30")
def n12_data(rt: Runtime, application_id: str, credit_request_id: str | None = None) -> dict[str, Any]:
    """Build the data of N-12, the risk-based pricing notice (12 CFR 1022.73(a)(1)).

    The notice names each agency whose report the decision or the pricing used, and the score of the pricing.
    """
    report_id, score_id = _used_for_pricing(rt, application_id, credit_request_id, "N-12")
    report_ids = dict.fromkeys([report_id, *_decision_report_ids(rt, application_id)])
    return {
        "creditor_name": _param(rt, "institution_name"),
        "agencies": [_agency(rt, found) for found in report_ids],
        "free_report_days": FREE_REPORT_DAYS,
        "scores": [_score(rt, report_id, score_id)],
    }


@implements("DL-30")
def n13_data(rt: Runtime, application_id: str, credit_request_id: str | None = None) -> dict[str, Any]:
    """Build the data of N-13, the credit score disclosure (12 CFR 1022.74(d)(1)(ii))."""
    report_id, score_id = _used_for_pricing(rt, application_id, credit_request_id, "N-13")
    score = _score(rt, report_id, score_id)
    return {
        "creditor_name": _param(rt, "institution_name"),
        "agency": _agency(rt, report_id),
        "score": score,
        "bars": _score_bars(score),
    }


# -- N-09, N-11 --------------------------------------------------------------------------------------


@implements("N-09")
def n09_data(rt: Runtime, application_id: str, credit_request_id: str | None = None) -> dict[str, Any]:
    """Read the latest committee decision for this application."""
    event = last_event(rt, application_id, "committee_decision_made")
    if event is None:
        raise FactError("No committee decision is on file.", spec_ids=("N-09",))
    return committee_notice_data(rt, event)


def committee_notice_data(rt: Runtime, event: Event) -> dict[str, Any]:
    upheld = event.payload.get("upheld")
    if not isinstance(upheld, bool):
        raise FactError("The committee decision needs an outcome.", spec_ids=("N-09",))
    reasons = _ranked_reasons(rt, event.payload.get("reasons")) if upheld else []
    if upheld and not reasons:
        raise FactError("An upheld denial needs at least one reason.", spec_ids=("N-09",))
    return {
        "creditor_name": _param(rt, "institution_name"),
        "decision": "Denial upheld" if upheld else "Denial reversed",
        "decided_on": event.occurred_at.astimezone(ZoneInfo(INSTITUTION_ZONE)).date().isoformat(),
        "reasons": reasons,
    }


@implements("N-11")
def n11_data(rt: Runtime, application_id: str, credit_request_id: str | None = None) -> dict[str, Any]:
    """Build the data of N-11: the borrower, the operations location and the credit type."""
    request_id = _credit_request(rt, application_id, credit_request_id)
    territory = current(rt.conn, "AR-12", application_id)
    counties = territory.details.get("operations_counties") if territory else None
    if not counties:
        raise FactError("The territory notice needs the counties of the financed operations from AR-12.")
    return {
        "creditor_name": _param(rt, "institution_name"),
        "borrower_name": _borrower_name(rt, application_id),
        "locations": [f"county code {county}" for county in counties],
        "credit_type": _label(rt, "credit_request.credit_form", _fact(rt, "credit_request", request_id, "credit_form")),
        "product": _label(rt, "credit_request.product_id", _fact(rt, "credit_request", request_id, "product_id")),
    }

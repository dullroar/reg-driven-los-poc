"""Project documented Closing Disclosure content into HMDA cells."""

from decimal import Decimal, InvalidOperation

from los.spec import implements


def _amount(value):
    try:
        if isinstance(value, (bool, float)) or value is None:
            return None
        result = Decimal(str(value))
        return result if result.is_finite() and result >= 0 else None
    except (InvalidOperation, ValueError):
        return None


def _cell(value, label, *, blank_zero=False):
    amount = _amount(value)
    if amount is None:
        return ["", f"The disclosed {label} needs review."]
    return ["" if blank_zero and amount == 0 else format(amount, "f"), ""]


@implements("119")
def disclosure_cells(snapshot):
    """Return values only where the structured disclosure establishes the amount."""
    disclosure = snapshot.get("closing_disclosure")
    disclosure = disclosure if isinstance(disclosure, dict) else {}
    costs = disclosure.get("costs")
    costs = costs if isinstance(costs, dict) else {}
    loan = disclosure.get("loan")
    loan = loan if isinstance(loan, dict) else {}
    settlement = disclosure.get("settlement")
    settlement = settlement if isinstance(settlement, dict) else {}
    charges = snapshot.get("settlement_charges")
    result = {"73": _cell(costs.get("loan_costs"), "total loan costs")}
    origination = Decimal(0)
    if isinstance(charges, list):
        for charge in charges:
            if not isinstance(charge, dict) or charge.get("section") is None:
                origination = None
                break
            if charge["section"] == "f1":
                paid = charge.get("paid")
                paid = paid if isinstance(paid, dict) else {}
                before, at = _amount(paid.get("borrower_before")), _amount(paid.get("borrower_at"))
                if before is None or at is None:
                    origination = None
                    break
                origination += before + at
    else:
        origination = None
    result["75"] = _cell(origination, "origination charges")
    points = costs.get("discount_points")
    if (
        points is None
        and isinstance(charges, list)
        and not any(isinstance(charge, dict) and charge.get("section") == "f1" for charge in charges)
        and all(isinstance(charge, dict) and charge.get("section") for charge in charges)
    ):
        points = 0
    result["76"] = _cell(points, "discount points", blank_zero=True)
    credit = costs.get("general_lender_credits")
    try:
        credit = -Decimal(str(credit))
    except (InvalidOperation, ValueError):
        credit = None
    result["77"] = _cell(credit, "lender credits", blank_zero=True)
    result["78"] = _cell(loan.get("interest_rate"), "interest rate")
    months = loan.get("prepayment_penalty_months")
    penalty_facts = {
        values["prepayment_penalty"] for values in (loan, settlement) if type(values.get("prepayment_penalty")) is bool
    }
    if months is None and penalty_facts == {False}:
        result["79"] = ["NA", ""]
    elif (
        penalty_facts == {True}
        and type(months) is int
        and months > 0
        and type(loan.get("term_months")) is int
        and months <= loan["term_months"]
    ):
        result["79"] = [str(months), ""]
    else:
        result["79"] = ["", "The prepayment penalty term needs review."]
    return result


def select_disclosure(rt, application_id, request_id, cutoff):
    """Select the latest unique, delivered original issued by the reporting cutoff."""
    import hashlib
    import json
    from datetime import date, datetime
    from zoneinfo import ZoneInfo

    from los.reports.hmda import INSTITUTION_ZONE
    from los.workflow.events import events_of

    now = rt.clock.now()
    events = events_of(rt, application_id, "notice_sent:N-08-CD")
    candidates = []
    uncertain = False
    rows = rt.conn.execute(
        "SELECT * FROM communication WHERE application_id = ? AND template_id = 'N-08-CD' AND is_copy = 0",
        (application_id,),
    )
    for row in rows:
        try:
            sent = datetime.fromisoformat(row["sent_at"])
            if sent.tzinfo is None:
                uncertain = True
                continue
            if sent > now or sent.astimezone(ZoneInfo(INSTITUTION_ZONE)).date() > cutoff:
                continue
            snapshot = json.loads(row["data_snapshot"])
            scope = snapshot.get("credit_request_id")
            if scope != request_id:
                if not scope:
                    uncertain = True
                continue
            issued = date.fromisoformat(snapshot["date_issued"])
            if issued != sent.astimezone(ZoneInfo(INSTITUTION_ZONE)).date():
                uncertain = True
                continue
            matches = [
                event
                for event in events
                if row["communication_id"] in event.payload.get("communication_ids", [])
                and event.payload.get("credit_request_id") == request_id
                and event.payload.get("method") == row["method"]
                and event.occurred_at == sent
                and event.recorded_at <= now
            ]
            if (
                len(matches) != 1
                or row["method"] not in {"in_person", "us_mail", "courier", "electronic"}
                or hashlib.sha256(row["content"].encode()).hexdigest() != row["content_sha256"]
            ):
                uncertain = True
                continue
            if issued <= cutoff:
                candidates.append((sent, snapshot, row, matches[0]))
        except (KeyError, TypeError, ValueError, AttributeError):
            uncertain = True
    if uncertain:
        return None, None
    if not candidates:
        return None, {"status": "absent", "cutoff": cutoff.isoformat()}
    latest = max(item[0] for item in candidates)
    matches = [item for item in candidates if item[0] == latest]
    if len(matches) != 1:
        return None, None
    _, snapshot, row, event = matches[0]
    return snapshot, {
        "communication_id": row["communication_id"],
        "event_id": event.event_id,
        "sha256": row["content_sha256"],
        "sent_at": row["sent_at"],
        "method": row["method"],
        "date_issued": snapshot["date_issued"],
        "cutoff": cutoff.isoformat(),
    }


def apply_cost_fields(rt, row, cutoff, *, evidence=None, disclosure_not_required=False):
    """Apply action and applicability rules, then use a verified disclosure."""
    action = row.get("action_taken_external")
    cells = row.setdefault("fig_values", {})
    targets = (73, 75, 76, 77, 78, 79)
    if action in {"2", "3", "4", "5", "6", "7", "8"}:
        cells["74"] = ["NA", ""]
    if action in {"2", "3", "4", "5", "7", "8"}:
        for number in (73, 75, 76, 77):
            cells[str(number)] = ["NA", ""]
    if action in {"3", "4", "5", "7"}:
        cells["78"] = ["NA", ""]
    reverse = cells.get("108", [""])[0]
    form = cells.get("109", [""])[0]
    business = row.get("business_purpose_flag")
    excluded = reverse == "1" or form == "1" or business is True or business == "true"
    if evidence is not None:
        for number in (*targets, 74):
            evidence.include(f"fig:{number}", "action_taken", "business_purpose_flag", "fig:108", "fig:109")
    if excluded:
        cells["74"] = ["NA", ""]
        for number in (73, 75, 76, 77):
            cells[str(number)] = ["NA", ""]
        if reverse == "1" or business is True or business == "true":
            cells["79"] = ["NA", ""]
    if action == "6":
        cells["79"] = ["NA", ""]
    if action in {"2", "8"}:
        from los.reports.hmda_fig_term_values import approved_rate_cell

        rate = approved_rate_cell(rt, row["application_id"], row["credit_request_id"], row.get("action_date"), evidence)
        if rate is not None:
            cells["78"] = rate
    if action in {"2", "3", "4", "5", "7", "8"} and not (reverse == "1" or business is True):
        from datetime import date, datetime
        from zoneinfo import ZoneInfo

        from los.clock import INSTITUTION_ZONE

        try:
            action_date = date.fromisoformat(row["action_date"])
            facts = rt.store.history("credit_request", row["credit_request_id"], "prepayment_penalty_months")
            candidates = [
                fact
                for fact in facts
                if fact.supporting_document_id
                and fact.as_of_date
                and date.fromisoformat(fact.as_of_date) <= action_date
                and datetime.fromisoformat(fact.collected_at).astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
                <= action_date
                and (
                    fact.superseded_at is None
                    or datetime.fromisoformat(fact.superseded_at).astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
                    > action_date
                )
            ]
            if len(candidates) == 1 and type(candidates[0].value) is int and candidates[0].value == 0:
                cells["79"] = ["NA", ""]
                if evidence is not None:
                    evidence.add("fig:79", "fact", candidates[0].fact_id)
                    evidence.add("fig:79", "record", candidates[0].supporting_document_id, name="document")
        except (KeyError, TypeError, ValueError):
            pass
    if action != "1":
        return
    snapshot, source = select_disclosure(rt, row["application_id"], row["credit_request_id"], cutoff)
    if snapshot is None:
        from los.reports.hmda_fig_format import _NEEDS_LATER_SOURCE

        no_cd_required = disclosure_not_required and source is not None
        for number in targets:
            if number in (73, 75, 76, 77) and (excluded or no_cd_required):
                cells[str(number)] = ["NA", ""]
                continue
            if number == 78 and no_cd_required:
                continue
            if number == 79 and (reverse == "1" or business is True or business == "true"):
                continue
            reason = _NEEDS_LATER_SOURCE.get(number, "The applicable Closing Disclosure needs review.")
            cells[str(number)] = ["", reason]
        return None
    projected = disclosure_cells(snapshot)
    applicable = reverse == "2" and form == "2" and business is False
    if not excluded and not applicable:
        for number in (73, 75, 76, 77, 79):
            projected[str(number)] = ["", "The transaction's HMDA applicability needs review."]
    disclosure = snapshot.get("closing_disclosure")
    settlement = disclosure.get("settlement") if isinstance(disclosure, dict) else None
    atr_subject = settlement.get("atr_subject") if isinstance(settlement, dict) else None
    if applicable and atr_subject is not True:
        projected["73"] = ["NA", ""] if atr_subject is False else ["", "Regulation Z ATR applicability needs review."]
    if excluded or (applicable and isinstance(atr_subject, bool)):
        cells["74"] = ["NA", ""]
    for number in (*targets, 74):
        if number == 74:
            if evidence is not None and cells.get("74") == ["NA", ""]:
                for name, value in source.items():
                    evidence.add(
                        "fig:74", "record" if name in {"communication_id", "event_id"} else "basis", value, name=name
                    )
            continue
        if number in (73, 75, 76, 77) and excluded:
            continue
        if number == 79 and (reverse == "1" or business is True or business == "true"):
            continue
        cells[str(number)] = projected[str(number)]
        if evidence is not None:
            field = f"fig:{number}"
            evidence.include(field, "action_taken")
            for name, value in source.items():
                evidence.add(field, "record" if name in {"communication_id", "event_id"} else "basis", value, name=name)

    return source

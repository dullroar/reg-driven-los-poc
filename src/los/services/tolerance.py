"""Request-scoped tolerance preview from documented disclosure and settlement evidence."""

import hashlib
import json
from datetime import datetime
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo

from los.calc.tolerance import Charge, ToleranceResult, calculate_tolerance
from los.calc.tolerance_revision import (
    ConstructionEvidence,
    CreditDisclosure,
    Revision,
    credit_revision_baseline,
    revised_baseline,
)
from los.clock import INSTITUTION_ZONE
from los.errors import FactError
from los.services.trid_completion import TOLERANCE_EVIDENCE, TOLERANCE_REVISION
from los.workflow.events import events_of


def _revision_policy(rt):
    """Select each revision condition on its own information or receipt date."""
    from los.deadlines.engine import checked_trid_clock
    from los.rdd_continuity import load_continuity_overlay
    from los.rules.sources import DatabaseSource
    from los.suite_data import _CONTINUITY_DIGEST, _TRUSTED_CONTINUITY_ROOT, read_los_setting

    source = DatabaseSource(rt.conn, rt.catalog, rt.params)

    def setting(key, day, unit, value_type):
        if source.binding_status() == "legacy":
            return "legacy"
        if source.binding_status() != "matched":
            return None
        row = read_los_setting(rt.conn, key, day, unit=unit, selector="event_date", value_type=value_type)
        if row is None:
            try:
                entries = [
                    item
                    for item in load_continuity_overlay(_TRUSTED_CONTINUITY_ROOT, expected_digest=_CONTINUITY_DIGEST)
                    if item["key"] == key
                ]
                first = min(datetime.fromisoformat(item["effective_start"]).date() for item in entries)
                if day < first:
                    row = read_los_setting(rt.conn, key, first, unit=unit, selector="event_date", value_type=value_type)
                    if row and row.bundle_id == source.matched_release():
                        return "legacy"
            except (OSError, ValueError, KeyError):
                return None
        return row.value if row and row.bundle_id == source.matched_release() else None

    def aggregate(day):
        value = setting("trid.revision.aggregate_changed_circumstance", day, "percent", "decimal")
        if value == "legacy":
            return Decimal("0.10")
        return value / 100 if isinstance(value, Decimal) and value.is_finite() and 0 <= value <= 100 else None

    def construction(day):
        value = setting("trid.revision.construction_delay", day, "none", "object")
        if value == "legacy":
            return (60, 60)
        if (
            not isinstance(value, dict)
            or value.get("expected_settlement_operator") != "gt"
            or value.get("reservation_required") != "clear and conspicuous statement in original disclosures"
        ):
            return None
        try:
            early = value["expected_settlement_after_original_days"]
            late = value["revision_before_consummation_days"]
            if not all(isinstance(x, str) and x.isascii() and x.isdigit() and int(x) > 0 for x in (early, late)):
                return None
            return int(early), int(late)
        except (KeyError, ValueError):
            return None

    return lambda name, day, legacy: checked_trid_clock(rt, name, day, legacy), aggregate, construction


def _revision_decision_policy(rt, day):
    """Check adopted D19 controls at the time revision information was received."""
    from los.rules.sources import DatabaseSource
    from los.suite_data import read_los_policy_adoption

    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    binding = source.binding_status()
    if binding == "legacy":
        return True
    if binding != "matched":
        return False
    for key, expected in (
        ("lender.d19.event_time_revision", "retain actual event time and original revision terms"),
        ("lender.d19.no_automatic_reset", "no restart from rounded aggregate alone"),
    ):
        adoption = read_los_policy_adoption(rt.conn, key, day, unit="none", selector="event_date", value_type="text")
        if adoption.bundle_id != source.matched_release():
            return False
        if adoption.status == "before_adoption":
            continue
        row = adoption.selected
        if adoption.status != "active" or row is None or row.bundle_id != adoption.bundle_id or row.value != expected:
            return False
    return True


def preview(rt, app, request, *, at=None, require_final=False):
    """Return a result only where the simple initial-LE history is complete.

    Revised-disclosure histories are held for review until their causal and timing
    evidence is resolved. The data is never borrowed from a sibling request.
    """
    when = at or rt.clock.now()
    closes = [event for event in events_of(rt, app, "EV-16") if event.occurred_at <= when]
    if closes:
        matches = [event for event in closes if request in event.payload.get("tolerance_results", {})]
        if len(matches) != 1:
            return None
        result = matches[0].payload["tolerance_results"][request]
        if not isinstance(result, dict):
            return None
        try:
            return ToleranceResult(
                *(Decimal(result[key]) for key in ("zero_excess", "group_excess", "credit_excess", "refund")),
                zero_charge_excesses={
                    key: Decimal(value) for key, value in result.get("zero_charge_excesses", {}).items()
                },
            )
        except (KeyError, ValueError, TypeError, AttributeError, InvalidOperation):
            return None
    rows = rt.conn.execute(
        "SELECT * FROM communication WHERE application_id = ? AND template_id = 'N-08-LE' AND is_copy = 0",
        (app,),
    ).fetchall()
    disclosures = []
    unscoped_times = []
    for row in rows:
        try:
            snapshot = json.loads(row["data_snapshot"])
            sent = datetime.fromisoformat(row["sent_at"])
            if sent > when:
                continue
            if not snapshot.get("credit_request_id"):
                unscoped_times.append(sent)
                continue
            if snapshot.get("credit_request_id") != request:
                continue
            if row["method"] not in {"in_person", "us_mail", "courier", "electronic"}:
                return None
            if hashlib.sha256(row["content"].encode()).hexdigest() != row["content_sha256"]:
                return None
            if not any(
                row["communication_id"] in e.payload.get("communication_ids", []) and e.occurred_at == sent
                for e in events_of(rt, app, "EV-05")
            ):
                return None
            disclosures.append((snapshot, sent, row))
        except (TypeError, ValueError, AttributeError):
            return None
    if not disclosures:
        return None
    disclosures.sort(key=lambda item: (item[1], item[2]["communication_id"]))
    initial, sent, initial_row = disclosures[0]
    if any(instant <= sent for instant in unscoped_times):
        return None
    records = [
        e
        for e in events_of(rt, app, TOLERANCE_EVIDENCE)
        if e.payload.get("credit_request_id") == request and e.occurred_at <= when
    ]
    final_records = [event for event in records if event.payload.get("settlement_final") is True]
    if len(final_records) > 1:
        return None
    if final_records:
        data = final_records[0].payload
    elif not require_final and len(records) == 1 and records[0].payload.get("settlement_final") is False:
        data = records[0].payload
    else:
        return None
    revision_events = [
        e
        for e in events_of(rt, app, TOLERANCE_REVISION)
        if e.payload.get("credit_request_id") == request and e.occurred_at <= when
    ]
    for change in events_of(rt, app, "EV-07"):
        if not (sent <= change.occurred_at <= when and change.payload.get("credit_request_id") in (None, request)):
            continue
        if not any(
            change.evidence_document_ids
            and set(change.evidence_document_ids) & set(revision.evidence_document_ids)
            and datetime.fromisoformat(revision.payload["information_received_at"]) == change.occurred_at
            for revision in revision_events
        ):
            return None
    causal_keys = [
        (e.evidence_document_ids, e.payload.get("information_received_at"), fee)
        for e in revision_events
        for fee in e.payload.get("affected_charges", {})
    ]
    if len(causal_keys) != len(set(causal_keys)):
        return None
    revised_ids = [e.payload.get("communication_id") for e in revision_events]
    if any(row["communication_id"] not in revised_ids for _, _, row in disclosures[1:]):
        return None
    try:
        estimated_specific = Decimal(data["estimated_specific_credits"])
        estimated_general = Decimal(data["estimated_general_credits"])
        if (estimated_specific or estimated_general) and (
            Decimal(initial["specific_lender_credits"]) != estimated_specific
            or Decimal(initial["general_lender_credits"]) != estimated_general
        ):
            return None
    except (KeyError, TypeError, ValueError, InvalidOperation):
        return None
    baseline = initial.get("tolerance_charges")
    if not isinstance(baseline, list):
        return None
    try:
        estimates = {item["fee_id"]: item for item in baseline}
        actuals = {item["fee_id"]: item for item in data["charges"]}
        request_fees = {
            row["id"] for row in rt.conn.execute("SELECT id FROM fee WHERE credit_request_id = ?", (request,))
        }
        if set(actuals) != request_fees:
            return None
        if (
            len(estimates) != len(baseline)
            or len(actuals) != len(data["charges"])
            or not estimates.keys() <= actuals.keys()
        ):
            return None
        # A new final charge has no estimated amount, but needs its own documented
        # T03 classification; its fee name does not establish a class.
        from los.workflow.fees import classify_fee, validate_fee_evidence

        for identifier in actuals.keys() - estimates.keys():
            evidence = rt.store.get("fee", identifier, "tolerance_evidence")
            bucket = rt.store.get("fee", identifier, "tolerance_bucket")
            if evidence is None or bucket is None:
                return None
            try:
                source_facts = {
                    key: value
                    for key, value in evidence.value.items()
                    if key not in {"list_delivered", "selected_off_list", "provider_list_event_id"}
                }
                validate_fee_evidence(source_facts)
                _, classified = classify_fee(evidence.value)
            except (FactError, ValueError, TypeError):
                return None
            if classified != bucket.value:
                return None
            estimates[identifier] = {"fee_id": identifier, "bucket": classified, "amount": "0"}
        for identifier, item in estimates.items():
            current = rt.store.get("fee", identifier, "tolerance_bucket")
            if current is None or current.value != item["bucket"]:
                return None
        first_cd = None
        cd_rows = rt.conn.execute(
            "SELECT * FROM communication WHERE application_id = ? AND template_id = 'N-08-CD' AND is_copy = 0", (app,)
        ).fetchall()
        for row in cd_rows:
            snap = json.loads(row["data_snapshot"])
            instant = datetime.fromisoformat(row["sent_at"])
            if snap.get("credit_request_id") == request and instant <= when:
                day = instant.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
                first_cd = min(first_cd, day) if first_cd else day
        clock, aggregate, construction_limits = _revision_policy(rt)
        revisions = []
        credit_baseline = estimated_specific + estimated_general
        credit_revision_seen = False
        for event in revision_events:
            if (
                event.payload.get("reason") in {"expiration", "rate_lock", "construction_delay"}
                and event.payload.get("reason_details", {}).get("original_communication_id")
                != initial_row["communication_id"]
            ):
                return None
            row = rt.conn.execute(
                "SELECT * FROM communication WHERE communication_id = ? AND application_id = ? AND is_copy = 0",
                (event.payload["communication_id"], app),
            ).fetchone()
            if row is None or row["template_id"] not in ("N-08-LE", "N-08-CD") or not event.evidence_document_ids:
                return None
            snapshot = json.loads(row["data_snapshot"])
            instant = datetime.fromisoformat(row["sent_at"])
            kind = "LE" if row["template_id"] == "N-08-LE" else "CD"
            event_kind = "EV-05" if kind == "LE" else "notice_sent:N-08-CD"
            if (
                snapshot.get("credit_request_id") != request
                or instant > when
                or hashlib.sha256(row["content"].encode()).hexdigest() != row["content_sha256"]
                or not any(
                    row["communication_id"] in e.payload.get("communication_ids", []) and e.occurred_at == instant
                    for e in events_of(rt, app, event_kind)
                )
            ):
                return None
            delivered = instant.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
            if kind == "LE" and row["received_at"]:
                received = datetime.fromisoformat(row["received_at"]).astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
            elif kind == "LE" and row["method"] != "in_person":
                from los.deadlines.engine import checked_presumed_receipt

                received = checked_presumed_receipt(rt, delivered)
                if received is None:
                    return None
            else:
                received = delivered
            revised_charges = snapshot.get("tolerance_charges")
            if not isinstance(revised_charges, list):
                return None
            info_day = (
                datetime.fromisoformat(event.payload["information_received_at"])
                .astimezone(ZoneInfo(INSTITUTION_ZONE))
                .date()
            )
            if not _revision_decision_policy(rt, info_day):
                return None
            construction = None
            if event.payload.get("reason") == "construction_delay":
                details = event.payload["reason_details"]
                reservation = initial["construction_reservation"]
                expected = datetime.fromisoformat(initial["construction_expected_settlement_on"]).date()
                if (
                    reservation != "We may issue revised disclosures at any time prior to 60 days before consummation."
                    or reservation not in initial_row["content"]
                    or expected.isoformat() not in initial_row["content"]
                ):
                    return None
                construction_fact = rt.store.get("credit_request", request, "initial_construction_of_dwelling")
                permit = (
                    datetime.fromisoformat(details["permit_issued_on"]).date() if details["permit_issued_on"] else None
                )
                construction = ConstructionEvidence(
                    sent.astimezone(ZoneInfo(INSTITUTION_ZONE)).date(),
                    expected,
                    bool(construction_fact and construction_fact.value is True),
                    True,
                    permit,
                )
            if event.payload.get("reason_details", {}).get("rate_dependent_credits") is True:
                if credit_revision_seen:
                    return None
                credit_revision_seen = True
                old = CreditDisclosure(
                    initial_row["communication_id"],
                    Decimal(initial["specific_lender_credits"]),
                    Decimal(initial["general_lender_credits"]),
                )
                new = CreditDisclosure(
                    row["communication_id"],
                    Decimal(snapshot["specific_lender_credits"]),
                    Decimal(snapshot["general_lender_credits"]),
                )
                for source, values in ((initial_row, (old.specific, old.general)), (row, (new.specific, new.general))):
                    if any(
                        f"{label}: {value}" not in source["content"]
                        for label, value in zip(
                            ("Specific lender credits", "General lender credits"), values, strict=True
                        )
                    ):
                        return None
                credit_baseline = credit_revision_baseline(
                    old,
                    new,
                    cause_document=event.evidence_document_ids[0],
                    reason="rate_lock",
                    information_on=info_day,
                    provided_on=delivered,
                    received_on=received,
                    disclosure_kind=kind,
                    consummation=when.astimezone(ZoneInfo(INSTITUTION_ZONE)).date(),
                    first_cd=first_cd,
                    calendars=rt.calendars,
                    clock=clock,
                )
                if credit_baseline is None:
                    return None
            revisions.append(
                Revision(
                    event.payload["reason"],
                    datetime.fromisoformat(event.payload["information_received_at"])
                    .astimezone(ZoneInfo(INSTITUTION_ZONE))
                    .date(),
                    delivered,
                    received,
                    kind,
                    {key: Decimal(value) for key, value in event.payload["affected_charges"].items()},
                    {item["fee_id"]: Decimal(item["amount"]) for item in revised_charges},
                    event.evidence_document_ids[0],
                    construction=construction,
                )
            )
        amounts = revised_baseline(
            {key: (item["bucket"], Decimal(item["amount"])) for key, item in estimates.items()},
            revisions,
            consummation=when.astimezone(ZoneInfo(INSTITUTION_ZONE)).date(),
            first_cd=first_cd,
            calendars=rt.calendars,
            clock=clock,
            aggregate_threshold=aggregate,
            construction_limits=construction_limits,
        )
        charges = [
            Charge(
                identifier,
                item["bucket"],
                amounts[identifier],
                Decimal(actuals[identifier]["amount"]),
                actuals[identifier]["obtained"],
            )
            for identifier, item in estimates.items()
        ]
        result = calculate_tolerance(
            charges,
            estimated_credits=credit_baseline,
            actual_credits=Decimal(data["actual_specific_credits"]) + Decimal(data["actual_general_credits"]),
            prior_refund=Decimal(data["prior_refund"]),
        )
        # A previous refund alone does not prove the corrected disclosure was sent.
        # Keep the legacy review occurrence instead of suppressing that duty.
        if result is not None and result.total_excess > 0 and result.refund == 0:
            return None
        # The cure API accepts cents; unresolved fractional-cent cures need review.
        if result is not None and result.refund != result.refund.quantize(Decimal("0.01")):
            return None
        return result
    except (KeyError, ValueError, TypeError, InvalidOperation):
        return None

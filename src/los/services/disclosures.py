"""Disclosures: one service function for each disclosure act (specification Part II sections 7.2 and 8).

Each function builds the data of its notice, sends the notice and so records the event that the deadline
rows wait for. The notice text comes from `los.notices`; this module only joins the pieces. The notices
N-01 and N-09 are sent by `los.services.decision` and `los.services.review`.

Recipients: the designated recipient of the application gets the original. The other primary applicants get
copies (N-R2). `recipients_of` gives the list, in that order.
"""

from __future__ import annotations

import hashlib
import json
from datetime import date, datetime
from zoneinfo import ZoneInfo

import los.deadlines.conditions  # noqa: F401 - the imports register the deadline functions and the event types
import los.deadlines.engine  # noqa: F401
import los.deadlines.notice_clocks  # noqa: F401
import los.deadlines.trid  # noqa: F401
from los import monitoring
from los.clock import INSTITUTION_ZONE
from los.db.connection import transaction
from los.deadlines.flood_escrow_evidence import paired_escrow_delivery
from los.deadlines.score_delivery import matching_stop, unavailable_score_timing
from los.deadlines.score_duties import active_duties, current_duty_id, registered_duties
from los.errors import ControlError, FactError, WorkflowError
from los.notices import content
from los.notices.render import appraisal_notice_data
from los.notices.send import METHODS, record_receipt, send_notice, territory_recipients
from los.notices.send import recipients_of as recipients_of
from los.rules import determinations
from los.rules.engine import run_rules
from los.runtime import Runtime
from los.spec import implements
from los.types import new_id
from los.workflow.events import Event, events_of, record_event

OBSERVED = "staff_observed"
APPRAISAL_NOTICE_EVENT = "appraisal_notice_sent"
APPRAISAL_COPY_EVENT = "appraisal_copy_delivered"
INCOMPLETENESS_EVENT = "notice_of_incompleteness_sent"


def _send(
    rt: Runtime,
    application_id: str,
    notice_id: str,
    data: dict,
    *,
    by: str,
    method: str,
    sent_at: datetime | None,
) -> list[str]:
    return send_notice(
        rt,
        application_id,
        notice_id,
        recipient_party_ids=recipients_of(rt, application_id),
        method=method,
        by=by,
        data=data,
        sent_at=sent_at,
    )


def record_receipt_of_notice(
    rt: Runtime, application_id: str, notice_id: str, received_at: datetime, *, by: str, basis: str = "actual"
) -> str:
    """Record the receipt of the original of the latest notice `notice_id` that has no receipt. Return its ID."""
    row = rt.conn.execute(
        "SELECT communication_id FROM communication WHERE application_id = ? AND template_id = ? AND is_copy = 0"
        " AND received_at IS NULL ORDER BY sent_at DESC, rowid DESC LIMIT 1",
        (application_id, notice_id),
    ).fetchone()
    if row is None:
        raise FactError(f"The application '{application_id}' has no sent notice {notice_id} that waits for a receipt.")
    record_receipt(rt, row["communication_id"], received_at, basis, by=by)
    return str(row["communication_id"])


# -- Regulation B: notice of incompleteness -----------------------------------------------------------


@implements("N-02", "DL-09")
def send_incompleteness_notice(
    rt: Runtime, application_id: str, *, by: str, method: str, sent_at: datetime | None = None
) -> list[str]:
    """Send N-02. The send meets DL-09 and starts the cure period (DL-09a).

    Retention counts from `notice_of_incompleteness_sent`, so the function records it too. The notice is written:
    an oral delivery stops with `ControlError`, and so does an application that is not `incomplete`.
    """
    if method == "oral":
        raise ControlError("N-02 requires written delivery.", spec_ids=("N-02",))
    when = sent_at or rt.clock.now()
    if when.tzinfo is None or when.utcoffset() is None:
        raise FactError("The send time needs a time zone.")
    data = content.n02_data(rt, application_id, when)
    ids = _send(rt, application_id, "N-02", data, by=by, method=method, sent_at=when)
    record_event(rt, application_id, INCOMPLETENESS_EVENT, by=by, occurred_at=when, payload={"communication_ids": ids})
    return ids


# -- Regulation Z: Loan Estimate and Closing Disclosure -----------------------------------------------


@implements("N-08", "057")
def send_loan_estimate(
    rt: Runtime,
    application_id: str,
    *,
    by: str,
    method: str,
    credit_request_id: str | None = None,
    sent_at: datetime | None = None,
    revision_reason: str | None = None,
) -> list[str]:
    """Send N-08-LE and retain revision lineage without changing EV-05."""
    when = sent_at or rt.clock.now()
    if when.tzinfo is None or when.utcoffset() is None:
        raise FactError("The send time needs a time zone.")
    data = content.n08_le_data(rt, application_id, credit_request_id, as_of=when)
    prior = []
    unscoped_history = False
    for row in rt.conn.execute(
        "SELECT communication_id, sent_at, data_snapshot, content, content_sha256 FROM communication "
        "WHERE application_id = ? AND template_id = 'N-08-LE' AND is_copy = 0 ORDER BY sent_at, rowid",
        (application_id,),
    ):
        try:
            snapshot = json.loads(row["data_snapshot"])
        except (TypeError, ValueError) as exc:
            raise FactError("The earlier Loan Estimate needs review before a revision.") from exc
        if snapshot.get("credit_request_id") == data["credit_request_id"]:
            prior.append(row)
        elif not snapshot.get("credit_request_id"):
            unscoped_history = True
    if unscoped_history:
        data["historical_baseline_review"] = True
        if revision_reason and not prior:
            raise FactError("The unscoped historical Loan Estimate cannot establish a revision.")
    if prior:
        if not isinstance(revision_reason, str) or not revision_reason.strip():
            raise FactError("A revised Loan Estimate needs a revision reason.")
        if datetime.fromisoformat(prior[-1]["sent_at"]) > when:
            raise FactError("A revision cannot precede the prior Loan Estimate.")
        for sent in (prior[0], prior[-1]):
            actual = [
                event
                for event in events_of(rt, application_id, "EV-05")
                if sent["communication_id"] in event.payload.get("communication_ids", [])
                and event.occurred_at == datetime.fromisoformat(sent["sent_at"])
            ]
            if len(actual) != 1 or hashlib.sha256(sent["content"].encode()).hexdigest() != sent["content_sha256"]:
                raise FactError("The earlier Loan Estimate delivery evidence needs review.")
        data["revision"] = {
            "previous_communication_id": prior[-1]["communication_id"],
            "reason": revision_reason.strip(),
        }
        try:
            original = json.loads(prior[0]["data_snapshot"])
            original_sent = datetime.fromisoformat(prior[0]["sent_at"])
            original_offer = datetime.fromisoformat(original["general"]["rate_lock"]["cost_offer_expires_at"])
            if original_sent.tzinfo is None or original_offer.tzinfo is None:
                raise ValueError("time zone is missing")
        except (KeyError, TypeError, ValueError) as exc:
            raise FactError("The original Loan Estimate offer expiry needs review before revision.") from exc
        request_count = rt.conn.execute(
            "SELECT COUNT(*) FROM credit_request WHERE application_id = ?", (application_id,)
        ).fetchone()[0]
        intents = [
            event
            for event in events_of(rt, application_id, "EV-06")
            if original_sent <= event.occurred_at <= when
            and event.occurred_at <= original_offer
            and event.recorded_at <= when
            and event.payload.get("method")
            and event.payload.get("who")
            and (
                event.payload.get("credit_request_id") == data["credit_request_id"]
                or (event.payload.get("credit_request_id") is None and request_count == 1)
            )
        ]
        if intents:
            data["general"]["rate_lock"].pop("cost_offer_expires_at", None)
    elif revision_reason:
        raise FactError("A first Loan Estimate cannot have a revision reason.")
    lock = data["general"]["rate_lock"]
    for field, label in (("cost_offer_expires_at", "closing cost offer"), ("rate_lock_expires_at", "rate lock")):
        if field in lock:
            try:
                expiry = datetime.fromisoformat(lock[field])
                if expiry.tzinfo is None or expiry.utcoffset() is None:
                    raise ValueError("time zone is missing")
            except (TypeError, ValueError) as exc:
                raise FactError(f"The {label} expiry needs a time zone.") from exc
            if expiry < when:
                raise FactError(f"The {label} has expired before the send time.")
    return _send(rt, application_id, "N-08-LE", data, by=by, method=method, sent_at=when)


def record_loan_estimate_receipt(
    rt: Runtime, application_id: str, received_at: datetime, *, by: str, basis: str = "actual"
) -> str:
    """Record that the consumer received the Loan Estimate. Return the communication ID."""
    return record_receipt_of_notice(rt, application_id, "N-08-LE", received_at, by=by, basis=basis)


@implements("N-08", "069")
def send_closing_disclosure(
    rt: Runtime,
    application_id: str,
    *,
    by: str,
    method: str,
    credit_request_id: str | None = None,
    sent_at: datetime | None = None,
) -> list[str]:
    """Send the supported Closing Disclosure or the existing demonstration summary."""
    when = sent_at or rt.clock.now()
    data = content.n08_cd_data(rt, application_id, credit_request_id, as_of=when)
    from los.notices.send import request_consummated_before

    details = {"credit_request_id": data["credit_request_id"]}
    post_consummation = request_consummated_before(rt, application_id, data["credit_request_id"], when)
    if post_consummation:
        data["post_consummation"] = True
        details["post_consummation"] = True
    if not post_consummation and "cd_wait_evidence" not in data:
        history = rt.conn.execute(
            "SELECT data_snapshot, sent_at FROM communication "
            "WHERE application_id = ? AND template_id = 'N-08-CD' AND is_copy = 0",
            (application_id,),
        ).fetchall()
        for row in history:
            try:
                if datetime.fromisoformat(row["sent_at"]) > when:
                    continue
                scope = json.loads(row["data_snapshot"]).get("credit_request_id")
            except (TypeError, ValueError, AttributeError) as exc:
                raise FactError("The corrected Closing Disclosure history needs review.") from exc
            if scope in (None, data["credit_request_id"]):
                raise FactError("The corrected Closing Disclosure needs documented actual wait evidence.")
    if not post_consummation and "cd_wait_evidence" in data:
        from los.notices.corrected_closing_disclosure import corrected_wait_decision, previous_closing_disclosure

        rows = rt.conn.execute(
            "SELECT * FROM communication WHERE application_id = ? AND template_id = 'N-08-CD' AND is_copy = 0",
            (application_id,),
        ).fetchall()
        try:
            prior = previous_closing_disclosure(
                rows, events_of(rt, application_id, "notice_sent:N-08-CD"), data["credit_request_id"], when
            )
            if prior is not None:
                previous, snapshot = prior
                decision = corrected_wait_decision(snapshot["cd_wait_evidence"], data["cd_wait_evidence"])
                correction = {
                    "previous_communication_id": previous["communication_id"],
                    "new_wait_required": decision["new_wait_required"],
                }
                data["correction"] = correction
                details["correction"] = correction
        except (KeyError, TypeError, ValueError) as exc:
            raise FactError(f"The corrected Closing Disclosure needs review: {exc}") from exc
    return send_notice(
        rt,
        application_id,
        "N-08-CD",
        recipient_party_ids=recipients_of(rt, application_id),
        method=method,
        by=by,
        data=data,
        sent_at=when,
        event_details=details,
    )


@implements("069")
def record_closing_disclosure_receipt(
    rt: Runtime, application_id: str, received_at: datetime, *, by: str, basis: str = "actual"
) -> str:
    """Record that the consumer received the Closing Disclosure (EV-14, which DL-05 uses)."""
    return record_receipt_of_notice(rt, application_id, "N-08-CD", received_at, by=by, basis=basis)


# -- Fair Credit Reporting Act: the notices of AR-18 --------------------------------------------------


def score_notice_context(
    rt: Runtime,
    application_id: str,
    notice_id: str,
    *,
    credit_request_id: str | None = None,
    recipient_party_id: str | None = None,
    joint_recipient_party_id: str | None = None,
) -> tuple[str, list[str]]:
    """Select a specific request and its recipients, without inferring a recipient from someone else's score."""
    request_id = content._credit_request(rt, application_id, credit_request_id)
    outcome = determinations.effective_outcome(rt.conn, "AR-18", request_id)
    if outcome in (None, "indeterminate"):
        raise ControlError("AR-18 does not yet decide the notice for this credit request.", spec_ids=("AR-18",))
    if outcome == "not_applicable":
        raise WorkflowError("AR-18 does not require a score notice for this credit request.", spec_ids=("AR-18",))
    available = {
        duty.party_id
        for duty in active_duties(rt, application_id)
        if duty.request_id == request_id and duty.notice_id == notice_id
    }
    if recipient_party_id is None:
        if len(available) != 1 or joint_recipient_party_id:
            raise FactError("Select the consumer for this credit request and notice.", field="recipient_party_id")
        recipient_party_id = next(iter(available))
    recipients = [recipient_party_id]
    if joint_recipient_party_id:
        if notice_id != "N-12" or joint_recipient_party_id == recipient_party_id:
            raise ControlError("A joint pricing notice needs two distinct consumers.", spec_ids=("DL-30",))
        recipients.append(joint_recipient_party_id)
    if not set(recipients) <= available:
        raise WorkflowError(
            "The notice kind does not match each selected consumer's duty.", spec_ids=("AR-18", "DL-30")
        )
    return request_id, recipients


def _score_notice_policy(rt: Runtime, day: date, notice_id: str) -> None:
    """Validate route policy and timing source without treating them as delivery evidence."""
    from los.rules.sources import DatabaseSource
    from los.suite_data import read_los_policy_adoption, read_los_setting

    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    if source.binding_status() == "legacy":
        return
    if source.binding_status() != "matched":
        raise ControlError("The dated score-notice policy needs review.", spec_ids=("DL-30",))
    expected = [
        (
            "lender.d18.other_notice_route" if notice_id == "N-12" else "lender.d18.residential_score_route",
            "ordinary risk-based pricing notice for other supported transactions"
            if notice_id == "N-12"
            else "document qualification per consumer",
        ),
        ("lender.d18.each_consumer_delivery", "evidence of delivery to each consumer"),
        ("lender.d18.report_score_use_separate", "record report and score use separately"),
    ]
    policies = [
        read_los_policy_adoption(rt.conn, key, day, unit="none", selector="event_date", value_type="text")
        for key, _ in expected
    ]
    if all(row.status == "before_adoption" and row.bundle_id == source.matched_release() for row in policies):
        return
    if not all(
        row.status == "active"
        and row.selected is not None
        and row.selected.bundle_id == source.matched_release()
        and row.selected.value == expected_value
        for row, (_, expected_value) in zip(policies, expected, strict=True)
    ):
        raise ControlError("The dated score-notice policy needs review.", spec_ids=("DL-30",))
    legal = read_los_setting(
        rt.conn, "fcra.risk_pricing.notice_timing", day, unit="none", selector="event_date", value_type="object"
    )
    if (
        legal is None
        or legal.bundle_id != source.matched_release()
        or legal.value
        != {
            "closed_end_latest": "before_consummation",
            "earliest": "approval_communicated",
            "open_end_latest": "before_first_transaction",
            "separate_cases": "account_review_and_contemporaneous_purchase",
        }
    ):
        raise ControlError("The dated score-notice timing needs review.", spec_ids=("DL-30",))


def _send_score_notice(
    rt: Runtime,
    application_id: str,
    notice_id: str,
    *,
    by: str,
    method: str,
    credit_request_id: str | None,
    recipient_party_id: str | None,
    joint_recipient_party_id: str | None,
    sent_at: datetime | None,
) -> list[str]:
    """Send the validated content and attach evidence to each selected duty."""
    with transaction(rt.conn):
        when = sent_at or rt.clock.now()
        if when.tzinfo is None or when.utcoffset() is None:
            raise FactError("The send time needs a UTC offset.")
        _score_notice_policy(rt, when.astimezone(ZoneInfo(INSTITUTION_ZONE)).date(), notice_id)
        request_id, recipients = score_notice_context(
            rt,
            application_id,
            notice_id,
            credit_request_id=credit_request_id,
            recipient_party_id=recipient_party_id,
            joint_recipient_party_id=joint_recipient_party_id,
        )
        if len(recipients) > 1 and method == "oral":
            raise ControlError("The joint pricing notice must show both addressees in writing.", spec_ids=("DL-30",))
        data = content.score_notice_data(rt, application_id, notice_id, request_id, recipients)
        if notice_id == "N-12":
            from los.deadlines.score_approval import approval_communicated

            if not all(approval_communicated(rt, application_id, request_id, party, when) for party in recipients):
                raise ControlError(
                    "Communicate the approval to each recipient before sending N-12.", spec_ids=("DL-30",)
                )
        duty_ids = {party: current_duty_id(rt, application_id, request_id, party, notice_id) for party in recipients}
        registered = registered_duties(rt, application_id)
        previous = {
            proved.event_id: proved
            for duty in registered
            if duty.trigger.event_id in duty_ids.values()
            and (proved := matching_stop(rt, application_id, duty, registered)) is not None
        }
        if previous:
            if len(previous) == 1:
                (proved,) = previous.values()
                supplied = proved.payload.get("score_duty_ids", {})
                proved_ids = {proved.payload.get("score_duty_id")} if len(recipients) == 1 else set(supplied.values())
                if set(duty_ids.values()) == proved_ids:
                    return list(proved.payload["communication_ids"])
            raise ControlError("Send only to consumers whose notice still needs delivery.", spec_ids=("DL-30",))
        from los.deadlines.ended_duties import lifecycle

        if lifecycle(rt, application_id).terminal is not None:
            raise WorkflowError(
                "A denied or withdrawn request cannot be given a new pricing notice.", spec_ids=("DL-30",)
            )
        from los.deadlines.score_delivery import consummation_events, first_transaction_events

        if any(when >= event.occurred_at for event in first_transaction_events(rt, application_id, request_id)):
            raise ControlError("The first transaction has occurred; review the notice timing.", spec_ids=("DL-30",))
        if any(
            when > closing.occurred_at or (notice_id == "N-12" and when == closing.occurred_at)
            for closing in consummation_events(rt, application_id, request_id)
        ):
            raise ControlError("The time to send this notice ended at consummation.", spec_ids=("DL-30",))
        if data["score_notice_route"] == "n13_f":
            from los.services.score_notice_basis import resolve

            basis = resolve(rt, application_id, request_id, recipients[0])
            if not unavailable_score_timing(basis.evidence or {}, when):
                raise ControlError(
                    "Review the prompt delivery time for this unavailable-score notice.", spec_ids=("DL-30",)
                )
        identity = {"credit_request_id": request_id, "score_notice_route": data["score_notice_route"]}
        if len(recipients) == 1:
            identity.update(score_duty_id=duty_ids[recipients[0]], score_notice_basis_id=data["score_notice_basis_id"])
        else:
            identity.update(score_duty_ids=duty_ids, score_notice_basis_ids=data["score_notice_basis_ids"])
        return send_notice(
            rt,
            application_id,
            notice_id,
            recipient_party_ids=recipients,
            method=method,
            by=by,
            data=data,
            sent_at=when,
            event_details=identity,
        )


@implements("AR-18", "DL-30")
def send_risk_based_pricing_notice(
    rt: Runtime,
    application_id: str,
    *,
    by: str,
    method: str,
    credit_request_id: str | None = None,
    recipient_party_id: str | None = None,
    joint_recipient_party_id: str | None = None,
    sent_at: datetime | None = None,
) -> list[str]:
    """Send N-12. 12 CFR 1022.73(b)(1) allows an oral, written or electronic notice."""
    return _send_score_notice(
        rt,
        application_id,
        "N-12",
        by=by,
        method=method,
        credit_request_id=credit_request_id,
        recipient_party_id=recipient_party_id,
        joint_recipient_party_id=joint_recipient_party_id,
        sent_at=sent_at,
    )


@implements("AR-18", "DL-30")
def send_credit_score_disclosure(
    rt: Runtime,
    application_id: str,
    *,
    by: str,
    method: str,
    credit_request_id: str | None = None,
    recipient_party_id: str | None = None,
    sent_at: datetime | None = None,
) -> list[str]:
    """Send N-13. The disclosure is written: an oral delivery stops (12 CFR 1022.74(d)(2))."""
    if method == "oral":
        raise ControlError("The credit score disclosure requires written delivery.", spec_ids=("DL-30",))
    return _send_score_notice(
        rt,
        application_id,
        "N-13",
        by=by,
        method=method,
        credit_request_id=credit_request_id,
        recipient_party_id=recipient_party_id,
        joint_recipient_party_id=None,
        sent_at=sent_at,
    )


# -- appraisals -------------------------------------------------------------------------------------


@implements("N-03", "066")
def send_appraisal_rights_notice(
    rt: Runtime, application_id: str, *, by: str, method: str, sent_at: datetime | None = None
) -> list[str]:
    """Send N-03. DL-13 and DL-15 wait for `appraisal_notice_sent`, so the function records it too."""
    ids = _send(rt, application_id, "N-03", appraisal_notice_data(rt), by=by, method=method, sent_at=sent_at)
    record_event(
        rt, application_id, APPRAISAL_NOTICE_EVENT, by=by, occurred_at=sent_at, payload={"communication_ids": ids}
    )
    return ids


def deliver_valuation_copy(
    rt: Runtime, application_id: str, valuation_id: str, *, by: str, method: str, delivered_at: datetime | None = None
) -> Event:
    """Record that a copy of a valuation went to the applicant (DL-14, DL-16 and their waiting rows).

    The valuation must be one of the application: its collateral is linked to a credit request of it.
    """
    found = rt.conn.execute(
        "SELECT 1 FROM valuation v JOIN collateral_link l ON l.collateral_id = v.collateral_id"
        " JOIN credit_request r ON r.id = l.credit_request_id WHERE v.id = ? AND r.application_id = ?",
        (valuation_id, application_id),
    ).fetchone()
    if found is None:
        raise FactError(f"The valuation '{valuation_id}' is not a valuation of the application '{application_id}'.")
    if not method:
        raise FactError("Say how the copy was delivered (method).")
    return record_event(
        rt,
        application_id,
        APPRAISAL_COPY_EVENT,
        by=by,
        occurred_at=delivered_at,
        payload={"valuation_id": valuation_id, "method": method},
    )


def _applicant(rt: Runtime, application_id: str, party_id: str) -> None:
    rows = rt.conn.execute(
        "SELECT id FROM application_party WHERE application_id = ? AND party_id = ?", (application_id, party_id)
    ).fetchall()
    if not any(
        (role := rt.store.get("application_party", row[0], "role"))
        and role.value in {"applicant", "co_applicant", "borrower", "co_borrower"}
        for row in rows
    ):
        raise FactError("Select an applicant of this application.")


def record_appraisal_waiver(
    rt: Runtime,
    application_id: str,
    *,
    by: str,
    applicant_party_id: str,
    waived_at: datetime,
    form: str,
    evidence: str,
    affirmative: bool,
    version_event_id: int | None = None,
) -> Event:
    """Record an affirmative oral or written election and its evidence; do not decide its legal effect."""
    _applicant(rt, application_id, applicant_party_id)
    if affirmative is not True or form not in ("oral", "written") or not evidence.strip():
        raise FactError("Select oral or written and describe the affirmative waiver evidence.")
    if version_event_id is not None and not any(
        event.event_id == version_event_id for event in events_of(rt, application_id, "EV-08")
    ):
        raise FactError("Select a completed valuation version on this application.")
    return record_event(
        rt,
        application_id,
        "appraisal_copy_waiver",
        by=by,
        occurred_at=waived_at,
        payload={
            "applicant_party_id": applicant_party_id,
            "form": form,
            "evidence": evidence,
            "affirmative": True,
            **({"version_event_id": version_event_id} if version_event_id is not None else {}),
        },
    )


def record_valuation_copy(
    rt: Runtime,
    application_id: str,
    *,
    by: str,
    valuation_id: str,
    version_event_id: int,
    recipient_party_id: str,
    method: str,
    delivered_at: datetime,
    received_at: datetime | None = None,
    receipt_evidence: str | None = None,
    prior_version_event_id: int | None = None,
    revision_description: str | None = None,
    no_value_calculation_method_impact: bool | None = None,
) -> Event:
    """Record a versioned copy and optional receipt and revision evidence; do not infer legal effect."""
    _applicant(rt, application_id, recipient_party_id)
    versions = {event.event_id: event for event in events_of(rt, application_id, "EV-08")}
    version = versions.get(version_event_id)
    if version is None or version.payload.get("valuation_id") != valuation_id:
        raise FactError("Select a completed version of this valuation on this application.")
    if method not in METHODS or method == "oral":
        raise FactError("Select a supported written delivery method.")
    electronic_ids = []
    if method == "electronic":
        from los.deadlines.valuation_evidence import electronic_copy_evidence

        electronic_ids = electronic_copy_evidence(
            rt, application_id, recipient_party_id, valuation_id, version_event_id, delivered_at
        )
    if delivered_at < version.occurred_at:
        raise FactError("Delivery cannot precede completion of the version.")
    if (received_at is None) != (not receipt_evidence or not receipt_evidence.strip()):
        raise FactError("Give both the receipt time and the evidence of receipt.")
    if received_at is not None and received_at < delivered_at:
        raise FactError("Receipt cannot precede delivery.")
    revision_fields = (prior_version_event_id, revision_description, no_value_calculation_method_impact)
    if any(value is not None for value in revision_fields):
        prior = versions.get(prior_version_event_id)
        if (
            prior is None
            or prior.event_id == version_event_id
            or (prior.occurred_at, prior.event_id) >= (version.occurred_at, version.event_id)
            or prior.payload.get("valuation_id") != valuation_id
            or not revision_description
            or not revision_description.strip()
            or no_value_calculation_method_impact is None
        ):
            raise FactError("Give an earlier version of this valuation, the revision description and its impact.")
    payload = {
        "valuation_id": valuation_id,
        "version_event_id": version_event_id,
        "recipient_party_id": recipient_party_id,
        "method": method,
        "received_at": received_at.isoformat() if received_at else None,
        "receipt_evidence": receipt_evidence,
        "prior_version_event_id": prior_version_event_id,
        "revision_description": revision_description,
        "no_value_calculation_method_impact": no_value_calculation_method_impact,
        **({"electronic_evidence_ids": electronic_ids} if electronic_ids else {}),
    }
    return record_event(rt, application_id, APPRAISAL_COPY_EVENT, by=by, occurred_at=delivered_at, payload=payload)


# -- Farm Credit Act and flood ----------------------------------------------------------------------


@implements("N-04")
def send_fca_disclosure(
    rt: Runtime,
    application_id: str,
    *,
    by: str,
    method: str,
    credit_request_id: str | None = None,
    sent_at: datetime | None = None,
) -> list[str]:
    """Send the FCA initial disclosure (N-04). The event `notice_sent:N-04` meets DL-24."""
    data = content.n04_data(rt, application_id, credit_request_id)
    if data.get("closing_group_id") and method == "oral":
        raise ControlError("The grouped FCA disclosure requires written delivery.", spec_ids=("N-04",))
    return send_notice(
        rt,
        application_id,
        "N-04",
        recipient_party_ids=recipients_of(rt, application_id),
        method=method,
        by=by,
        data=data,
        sent_at=sent_at,
        event_details={"credit_request_id": data["credit_request_id"], "closing_group_id": data["closing_group_id"]},
    )


def send_rate_review_notice(
    rt: Runtime, application_id: str, *, by: str, method: str, sent_at: datetime | None = None
) -> list[str]:
    """Send N-05. It stops with `ControlError` when the institution has no differential rates."""
    return _send(
        rt, application_id, "N-05", content.n05_data(rt, application_id), by=by, method=method, sent_at=sent_at
    )


@implements("073")
def send_flood_notice(
    rt: Runtime,
    application_id: str,
    *,
    by: str,
    method: str,
    credit_request_id: str | None = None,
    sent_at: datetime | None = None,
) -> list[str]:
    """Send N-06 and the escrow notice with it when that notice applies."""
    return _send_flood_pair(
        rt, application_id, "N-06", by=by, method=method, credit_request_id=credit_request_id, sent_at=sent_at
    )


def record_flood_notice_receipt(
    rt: Runtime, application_id: str, received_at: datetime, *, by: str, basis: str = "actual"
) -> str:
    """Record that the borrower received N-06. This event (`notice_received:N-06`) meets DL-27."""
    return record_receipt_of_notice(rt, application_id, "N-06", received_at, by=by, basis=basis)


def send_flood_escrow_notice(
    rt: Runtime,
    application_id: str,
    *,
    by: str,
    method: str,
    credit_request_id: str | None = None,
    sent_at: datetime | None = None,
) -> list[str]:
    """Send N-07 with N-06, or return the existing matching delivery."""
    return _send_flood_pair(
        rt, application_id, "N-07", by=by, method=method, credit_request_id=credit_request_id, sent_at=sent_at
    )


def _send_flood_pair(
    rt: Runtime,
    application_id: str,
    requested: str,
    *,
    by: str,
    method: str,
    credit_request_id: str | None,
    sent_at: datetime | None,
) -> list[str]:
    from los.rules.flood_escrow_projection import request_escrow

    if method not in METHODS:
        raise FactError(f"'{method}' is not a delivery method. The methods are: {', '.join(METHODS)}.")
    if method == "oral":
        raise ControlError("The flood notices require written delivery.", spec_ids=("N-06", "N-07"))
    data06 = content.n06_data(rt, application_id, credit_request_id)
    request_id = data06["credit_request_id"]
    projection = request_escrow(rt, request_id)
    data07 = content.n07_data(rt, application_id, request_id) if projection.notice_required is True else None
    if requested == "N-07" and data07 is None:
        raise ControlError(
            "The flood escrow notice is not yet established for this credit request.", spec_ids=("N-07",)
        )
    if data07 is not None:
        previous = paired_escrow_delivery(rt, application_id, request_id)
        from los.deadlines.ended_duties import lifecycle

        reversal = lifecycle(rt, application_id).epoch
        from los.deadlines.flood_duties import active_duties

        current_notices = [
            d for d in active_duties(rt, application_id) if d.rule_id == "DL-27" and d.request_id == request_id
        ]
        if (
            previous
            and all(
                (previous[0].occurred_at, previous[0].event_id) >= (d.trigger.occurred_at, d.trigger.event_id)
                for d in current_notices
            )
            and previous[0].payload.get("method") == method
            and (sent_at is None or previous[0].occurred_at == sent_at)
            and (
                reversal is None
                or (previous[0].occurred_at, previous[0].event_id) >= (reversal.occurred_at, reversal.event_id)
            )
        ):
            return list(previous[0 if requested == "N-06" else 1].payload["communication_ids"])
    when = sent_at or rt.clock.now()
    recipients = recipients_of(rt, application_id)
    with transaction(rt.conn):
        if data07 is None:
            return send_notice(
                rt,
                application_id,
                "N-06",
                recipient_party_ids=recipients,
                method=method,
                by=by,
                data=data06,
                sent_at=when,
                event_details={"credit_request_id": request_id},
            )
        pair_id = new_id()
        identity = {"credit_request_id": request_id, "flood_notice_pair_id": pair_id}
        ids07 = send_notice(
            rt,
            application_id,
            "N-07",
            recipient_party_ids=recipients,
            method=method,
            by=by,
            data=data07,
            sent_at=when,
            event_details=identity,
        )
        ids06 = send_notice(
            rt,
            application_id,
            "N-06",
            recipient_party_ids=recipients,
            method=method,
            by=by,
            data=data06,
            sent_at=when,
            event_details={**identity, "paired_communication_ids": ids07},
        )
    return ids06 if requested == "N-06" else ids07


# -- territory and monitoring information -----------------------------------------------------------


def send_territory_notice(
    rt: Runtime,
    application_id: str,
    *,
    by: str,
    method: str,
    credit_request_id: str | None = None,
    sent_at: datetime | None = None,
) -> list[str]:
    """Send N-11 and record the fact `territory_notice_sent_on`, which AR-12 reads. Then run the rules."""
    data = content.n11_data(rt, application_id, credit_request_id)
    with transaction(rt.conn):
        ids = send_notice(
            rt,
            application_id,
            "N-11",
            data=data,
            recipient_party_ids=territory_recipients(rt, application_id),
            by=by,
            method=method,
            sent_at=sent_at,
        )
        when = sent_at if sent_at is not None else rt.clock.now()
        rt.store.set(
            "application", application_id, "territory_notice_sent_on", when.date(), source=OBSERVED, collected_by=by
        )
        run_rules(rt, application_id, by=by)
    return ids


@implements("MI-1")
def request_monitoring_information(
    rt: Runtime, application_id: str, *, by: str, method: str, sent_at: datetime | None = None
) -> list[str]:
    """Send N-10, only when `should_request` is true. The notice holds no monitoring data (it is restricted)."""
    decision = monitoring.should_request(rt, application_id)
    if not decision.requested:
        raise ControlError(f"No monitoring information is requested: {decision.basis}", spec_ids=("MI-1",))
    return _send(
        rt, application_id, "N-10", content.n10_data(rt, application_id), by=by, method=method, sent_at=sent_at
    )

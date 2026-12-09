"""Disclosures: one service function for each disclosure act (specification Part II sections 7.2 and 8).

Each function builds the data of its notice, sends the notice and so records the event that the deadline
rows wait for. The notice text comes from `los.notices`; this module only joins the pieces. The notices
N-01 and N-09 are sent by `los.services.decision` and `los.services.review`.

Recipients: the designated recipient of the application gets the original. The other primary applicants get
copies (N-R2). `recipients_of` gives the list, in that order.
"""

from __future__ import annotations

from datetime import datetime

import los.deadlines.conditions  # noqa: F401 - the imports register the deadline functions and the event types
import los.deadlines.engine  # noqa: F401
import los.deadlines.notice_clocks  # noqa: F401
import los.deadlines.trid  # noqa: F401
from los import monitoring
from los.db.connection import transaction
from los.deadlines.score_duties import current_duty_id
from los.errors import ControlError, FactError
from los.notices import content
from los.notices.render import appraisal_notice_data
from los.notices.send import METHODS, record_receipt, send_notice, territory_recipients
from los.notices.send import recipients_of as recipients_of
from los.rules.engine import run_rules
from los.runtime import Runtime
from los.spec import implements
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
    data = content.n02_data(rt, application_id, sent_at)
    ids = _send(rt, application_id, "N-02", data, by=by, method=method, sent_at=sent_at)
    record_event(
        rt, application_id, INCOMPLETENESS_EVENT, by=by, occurred_at=sent_at, payload={"communication_ids": ids}
    )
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
) -> list[str]:
    """Send the Loan Estimate summary (N-08-LE). The send records EV-05, which DL-01 and DL-02 use."""
    data = content.n08_le_data(rt, application_id, credit_request_id)
    return _send(rt, application_id, "N-08-LE", data, by=by, method=method, sent_at=sent_at)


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
    """Send the Closing Disclosure summary (N-08-CD)."""
    data = content.n08_cd_data(rt, application_id, credit_request_id)
    return _send(rt, application_id, "N-08-CD", data, by=by, method=method, sent_at=sent_at)


@implements("069")
def record_closing_disclosure_receipt(
    rt: Runtime, application_id: str, received_at: datetime, *, by: str, basis: str = "actual"
) -> str:
    """Record that the consumer received the Closing Disclosure (EV-14, which DL-05 uses)."""
    return record_receipt_of_notice(rt, application_id, "N-08-CD", received_at, by=by, basis=basis)


# -- Fair Credit Reporting Act: the notices of AR-18 --------------------------------------------------


def _send_score_notice(
    rt: Runtime,
    application_id: str,
    notice_id: str,
    data: dict,
    *,
    by: str,
    method: str,
    credit_request_id: str | None,
    sent_at: datetime | None,
) -> list[str]:
    """Send to the person whose score the notice prints, with no copy. The send records the DL-30 event."""
    request_id = content._credit_request(rt, application_id, credit_request_id)
    party_id = content.score_notice_recipient(rt, application_id, notice_id, request_id)
    duty_id = current_duty_id(rt, application_id, request_id, party_id, notice_id)
    return send_notice(
        rt,
        application_id,
        notice_id,
        recipient_party_ids=[party_id],
        method=method,
        by=by,
        data=data,
        sent_at=sent_at,
        event_details={"credit_request_id": request_id, "score_duty_id": duty_id},
    )


@implements("AR-18", "DL-30")
def send_risk_based_pricing_notice(
    rt: Runtime,
    application_id: str,
    *,
    by: str,
    method: str,
    credit_request_id: str | None = None,
    sent_at: datetime | None = None,
) -> list[str]:
    """Send N-12. 12 CFR 1022.73(b)(1) allows an oral, written or electronic notice."""
    data = content.n12_data(rt, application_id, credit_request_id)
    return _send_score_notice(
        rt,
        application_id,
        "N-12",
        data,
        by=by,
        method=method,
        credit_request_id=credit_request_id,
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
    sent_at: datetime | None = None,
) -> list[str]:
    """Send N-13. The disclosure is written: an oral delivery stops (12 CFR 1022.74(d)(2))."""
    if method == "oral":
        raise ControlError("The credit score disclosure requires written delivery.", spec_ids=("DL-30",))
    data = content.n13_data(rt, application_id, credit_request_id)
    return _send_score_notice(
        rt,
        application_id,
        "N-13",
        data,
        by=by,
        method=method,
        credit_request_id=credit_request_id,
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
    return _send(rt, application_id, "N-04", data, by=by, method=method, sent_at=sent_at)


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
    """Send the notice of special flood hazards (N-06)."""
    data = content.n06_data(rt, application_id, credit_request_id)
    return _send(rt, application_id, "N-06", data, by=by, method=method, sent_at=sent_at)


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
    """Send N-07. It stops with `ControlError` when AR-16 does not require a flood escrow."""
    data = content.n07_data(rt, application_id, credit_request_id)
    return _send(rt, application_id, "N-07", data, by=by, method=method, sent_at=sent_at)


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

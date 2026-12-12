"""A scoped documentary assessment; no communications, content verification or Reg Z assessment."""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Evidence:
    kind: str
    request_id: str
    recipient_id: str
    terms_version: str
    occurred_at: datetime
    evidence_id: str
    source_kind: str
    retainable: object = None
    mapr_statement: object = None
    payment_description: object = None
    number_placement: object = None
    placement_evidence_id: object = None
    toll_free: object = None
    number: object = None
    placed_number: object = None
    directed_for_application: object = None
    available_from: object = None
    reasonable_duration: object = None
    available_through: object = None


@dataclass(frozen=True)
class Assessment:
    status: str
    written_evidence_id: str | None = None
    oral_evidence_id: str | None = None
    placement_evidence_id: str | None = None
    regulation_z_assessed: bool = False


def _aware(value):
    return isinstance(value, datetime) and value.tzinfo is not None and value.utcoffset() is not None


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def assess(request_id, recipient_id, terms_version, obligation_at, evidence, *, as_of=None):
    """At obligation, accept a documented direct oral or qualifying no-call toll-free route.

    Contents, duration, identity and evidence are supplied by a trusted adapter and not verified here.
    """
    if not all(_text(value) for value in (request_id, recipient_id, terms_version)) or not _aware(obligation_at):
        return Assessment("review")
    current = as_of if as_of is not None else obligation_at
    if not _aware(current) or current < obligation_at:
        return Assessment("review")
    scoped = [
        item
        for item in evidence
        if isinstance(item, Evidence)
        and item.request_id == request_id
        and item.recipient_id == recipient_id
        and item.terms_version == terms_version
        and item.source_kind == "actual"
        and _text(item.evidence_id)
        and _aware(item.occurred_at)
        and item.occurred_at <= obligation_at
        and item.occurred_at <= current
    ]
    if len({item.evidence_id for item in scoped}) != len(scoped):
        return Assessment("review")
    for written in scoped:
        if (
            written.kind != "written"
            or written.retainable is not True
            or written.mapr_statement is not True
            or written.payment_description is not True
        ):
            continue
        for oral in scoped:
            if oral.mapr_statement is not True or oral.payment_description is not True:
                continue
            if oral.kind == "oral_in_person":
                return Assessment("met", written.evidence_id, oral.evidence_id)
            if (
                oral.kind != "oral_tollfree"
                or oral.toll_free is not True
                or oral.reasonable_duration is not True
                or not _text(oral.number)
                or not _aware(oral.available_from)
                or not _aware(oral.available_through)
                or oral.available_from > oral.occurred_at
                or oral.available_through < oral.occurred_at
                or oral.available_through > current
            ):
                continue
            for placed in scoped:
                placement = (
                    oral.number_placement == "written_disclosure" and placed.evidence_id == written.evidence_id
                ) or (
                    oral.number_placement == "directed_application"
                    and placed.kind == "directed_application"
                    and placed.directed_for_application is True
                )
                if (
                    placement
                    and placed.evidence_id == oral.placement_evidence_id
                    and placed.placed_number == oral.number
                    and placed.occurred_at <= oral.occurred_at
                ):
                    return Assessment("met", written.evidence_id, oral.evidence_id, placed.evidence_id)
    return Assessment("review")

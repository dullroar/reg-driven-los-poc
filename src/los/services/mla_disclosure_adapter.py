"""Port for independently authenticated documentary MLA disclosure evidence.

This is not a persistence or API implementation. The caller must obtain the case
and records from trusted, scoped, immutable storage; posted booleans are not proof.
"""

from dataclasses import dataclass
from datetime import datetime

from los.services.mla_disclosure_assessment import Assessment, Evidence, assess


@dataclass(frozen=True)
class Case:
    application_id: str
    request_id: str
    recipient_id: str
    terms_version: str
    obligation_at: datetime
    as_of: datetime
    request_scoped: bool
    primary_consumer: bool
    terms_verified: bool


@dataclass(frozen=True)
class DocumentaryRecord:
    event_id: int
    application_id: str
    request_id: str
    recipient_id: str
    terms_version: str
    document_id: str
    document_scoped: bool
    evidence: Evidence
    simulation: bool


def evaluate(case: Case, records: list[DocumentaryRecord]) -> Assessment:
    """Evaluate authenticated records; does not establish Reg Z compliance."""
    if not all((case.request_scoped is True, case.primary_consumer is True, case.terms_verified is True)):
        return Assessment("review")
    scoped = []
    for record in records:
        if not isinstance(record, DocumentaryRecord) or record.simulation is not False:
            continue
        if (
            record.application_id != case.application_id
            or record.request_id != case.request_id
            or record.recipient_id != case.recipient_id
            or record.terms_version != case.terms_version
            or record.document_scoped is not True
            or not isinstance(record.document_id, str)
            or not record.document_id.strip()
            or not isinstance(record.event_id, int)
            or isinstance(record.event_id, bool)
            or record.event_id <= 0
            or not isinstance(record.evidence, Evidence)
            or record.evidence.evidence_id != str(record.event_id)
        ):
            continue
        scoped.append(record.evidence)
    return assess(case.request_id, case.recipient_id, case.terms_version, case.obligation_at, scoped, as_of=case.as_of)


def current_terms_id(rt, application_id: str, request_id: str, stage: str) -> str | None:
    """Select newest immutable terms within the request and trusted workflow stage."""
    if stage not in ("approved", "executed", "booked"):
        return None
    row = rt.conn.execute(
        "SELECT t.term_set_id FROM term_set t JOIN credit_request r ON r.id=t.credit_request_id "
        "WHERE r.application_id=? AND r.id=? AND t.stage=? ORDER BY t.term_set_id DESC LIMIT 1",
        (application_id, request_id, stage),
    ).fetchone()
    return str(row[0]) if row is not None else None

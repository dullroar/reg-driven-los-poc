"""Evidence for the coverage of FCA Part 617 Subpart D.

This does not decide the separate duties in Subparts B and C. A request-level
authority is necessary because one application can contain several requests.
The consumer purpose of a request is not a Subpart D exclusion.
"""

from dataclasses import dataclass

from los.rules.determinations import effective_outcome
from los.runtime import Runtime
from los.spec import implements

CITATION = "12 CFR 617.7000, 617.7300; FCA borrower rights examination manual"


@dataclass(frozen=True)
class Scope:
    """The result of the Subpart D coverage test for one request."""

    state: str
    reason: str
    citation: str = CITATION


@implements("094")
def decision_scope(rt: Runtime, application_id: str, request_id: str) -> Scope:
    """Return covered, excluded or unknown without changing the application."""
    if not rt.conn.execute(
        "SELECT 1 FROM credit_request WHERE id = ? AND application_id = ?", (request_id, application_id)
    ).fetchone():
        return Scope("unknown", "The credit request does not belong to the application.")
    day = rt.clock.today()
    institution = rt.params.get("institution_type", day)
    if rt.conn.execute("SELECT 1 FROM rdd_binding WHERE singleton=1").fetchone() is not None:
        from los.suite_data import read_los_setting

        selected = read_los_setting(
            rt.conn, "policy.native.institution_type", day, unit="none", selector="effective_date", value_type="text"
        )
        if selected is None or institution is None or selected.value != institution[0]:
            return Scope("unknown", "Review the dated institutional profile and release binding.")
    if not institution or institution[0] != "ACA":
        return Scope("unknown", "Review whether this institution is a qualified lender.")
    fact = rt.store.get("credit_request", request_id, "fca_lending_authority")
    authority = fact.value if fact else None
    if authority in {"rural_home_613_3030", "farm_service_613_3020"}:
        return Scope("excluded", "The documented credit request authority is excluded from Subpart D decision notices.")
    if authority == "producer" and effective_outcome(rt.conn, "AR-10", application_id) == "farmer_rancher_aquatic":
        return Scope(
            "covered", "The ACA credit request uses producer authority and the applicant qualifies as a producer."
        )
    return Scope("unknown", "Review the credit request authority and the applicant's producer eligibility.")

"""Assess pre-reversal evidence without changing prior deadline history.

The current condition event does not identify the request, property and act it
proved. The flood record does not verify the basis on the SFHDF or whether an
applicable map update occurred. A note or a document ID alone does not prove
those matters. Leave the new occurrence open until it has matching evidence.
"""

from dataclasses import dataclass

from los.deadlines.ended_duties import lifecycle
from los.runtime import Runtime
from los.workflow.events import Event

RULES = frozenset({"DL-17", "DL-26", "DL-27", "DL-28", "DL-29", "DL-33", "DL-34"})


@dataclass(frozen=True)
class Reuse:
    """Whether the prior act proves the current occurrence, and why."""

    allowed: bool
    reason: str


def prior_reuse(
    rt: Runtime,
    application_id: str,
    rule_id: str,
    prior_event: Event,
    *,
    reversal_event: Event,
    subject_id: str,
) -> Reuse:
    """Assess only a prior act against a genuine recorded denial reversal.

    This is deliberately not a validator for a fresh act after reversal. It
    does not change the status or evidence of the historical occurrence.
    """
    if rule_id not in RULES:
        return Reuse(False, "This deadline has no prior-act reuse assessment.")
    if (
        prior_event.application_id != application_id
        or reversal_event.application_id != application_id
        or not subject_id
    ):
        return Reuse(False, "The application or subject of the evidence does not match.")
    reversals = lifecycle(rt, application_id).reversals
    if not any(event.event_id == reversal_event.event_id for event, _denial in reversals):
        return Reuse(False, "The event is not a recorded reversal of a denial.")
    if (prior_event.occurred_at, prior_event.event_id) >= (reversal_event.occurred_at, reversal_event.event_id):
        return Reuse(False, "The act is not before this reversal; use the normal evidence path.")
    if rule_id == "DL-26":
        return Reuse(False, "Review the form, original basis, property, map changes and transaction before reuse.")
    if rule_id == "DL-27":
        return Reuse(False, "Review the written notice, recipient, receipt, transaction and lead time before reuse.")
    if rule_id == "DL-28":
        return Reuse(False, "Review the policy, property, term and transaction before reuse.")
    if rule_id == "DL-29":
        return Reuse(False, "Review the escrow notice, transaction and applicable conditions before reuse.")
    return Reuse(False, "Review the prior act and its link to this credit request and duty before reuse.")

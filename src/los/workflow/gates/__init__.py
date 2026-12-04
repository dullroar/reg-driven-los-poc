"""The gate frame (specification 7.3, DT-1; architecture section 11).

A gate is a hard stop before an act. It returns the list of what blocks the act. Each blocker has a code,
a plain text and the specification ID behind it, so that a screen can show it. A gate never raises for a business
reason. An `indeterminate` or absent determination that a gate reads is a blocker (DT-1).

A gate is a function `(rt, application_id, **context) -> GateResult` with the decorator `@gate("G-03")`.
`check(rt, gate_id, application_id, **context)` is the one way to run a gate by its ID.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass

from los.deadlines import notice_clocks, trid  # noqa: F401  (the deadline functions register with the engine)
from los.deadlines.conditions import condition_state
from los.deadlines.engine import deadlines_of
from los.errors import WorkflowError
from los.rules import determinations
from los.runtime import Runtime
from los.spec import implements

SATISFIED_STATUSES = ("met", "waived", "not_applicable")


@dataclass(frozen=True)
class Blocker:
    """One reason why an act is stopped."""

    code: str
    text: str
    spec_id: str


@dataclass(frozen=True)
class GateResult:
    """The result of a gate. `passed` is true when `blockers` is empty."""

    passed: bool
    blockers: tuple[Blocker, ...] = ()


GateFunction = Callable[..., GateResult]

# {gate ID: gate function}. The decorator `gate` fills it when the module of the gate is imported.
GATES: dict[str, GateFunction] = {}


def gate(gate_id: str) -> Callable[[GateFunction], GateFunction]:
    """Register a gate function under its ID (for example `G-03`)."""

    def register(function: GateFunction) -> GateFunction:
        GATES[gate_id] = function
        return function

    return register


def result_of(blockers: Iterable[Blocker]) -> GateResult:
    """Make a `GateResult` from a list of blockers."""
    found = tuple(blockers)
    return GateResult(passed=not found, blockers=found)


def check(rt: Runtime, gate_id: str, application_id: str, **context: object) -> GateResult:
    """Run the gate `gate_id`. Raise `WorkflowError` when no such gate is registered."""
    function = GATES.get(gate_id)
    if function is None:
        raise WorkflowError(f"The gate '{gate_id}' is not registered.")
    return function(rt, application_id, **context)


@implements("DT-1")
def determination_blockers(rt: Runtime, subject_id: str, rule_ids: Iterable[str]) -> list[Blocker]:
    """One blocker for each rule whose determination is absent or `indeterminate` (DT-1).

    `subject_id` is the subject of the rules (the application for most of them). An approved override
    of the determination passes (`effective_outcome`).
    """
    blockers: list[Blocker] = []
    for rule_id in rule_ids:
        outcome = determinations.effective_outcome(rt.conn, rule_id, subject_id)
        if outcome is None:
            blockers.append(
                Blocker(
                    f"{rule_id}_MISSING",
                    f"The determination {rule_id} of '{subject_id}' is not on file.",
                    rule_id,
                )
            )
        elif determinations.is_blocking(outcome):
            blockers.append(
                Blocker(
                    f"{rule_id}_INDETERMINATE",
                    f"The determination {rule_id} of '{subject_id}' is indeterminate. A fact is missing.",
                    rule_id,
                )
            )
    return blockers


def condition_blocker(rt: Runtime, application_id: str, deadline_rule_id: str) -> Blocker | None:
    """Return a blocker when the condition deadline `deadline_rule_id` is not satisfied, else `None`.

    The deadline rows decide: `met`, `waived` and `not_applicable` pass, and an `open` or `missed` row blocks.
    With no row, the condition passes only when the duty does not apply (`condition_state`).
    """
    rows = [r for r in deadlines_of(rt, application_id) if r.deadline_rule_id == deadline_rule_id]
    if rows:
        unmet = [r for r in rows if r.status not in SATISFIED_STATUSES]
        if not unmet:
            return None
        text = f"The condition {deadline_rule_id} is not satisfied (status '{unmet[0].status}')."
    elif condition_state(rt, application_id, deadline_rule_id) == "not_applicable":
        return None
    else:
        text = f"The condition {deadline_rule_id} is not satisfied. No record of it is on file."
    return Blocker(f"{deadline_rule_id}_NOT_MET", text, deadline_rule_id)


from los.workflow.gates import g01_g04  # noqa: E402,F401  (registers G-01 to G-04)

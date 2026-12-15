"""The contract of an applicability rule (specification Part II, section 5).

A rule is a pure function. It reads facts, parameters and the outcomes of earlier rules through a
`RuleContext`, and it returns a `Result`. It does not read the database, the clock or the network.

    @rule("AR-03", subject="credit_request", depends_on=("AR-01",))
    @implements("AR-03")
    def reg_z_coverage(ctx: RuleContext, credit_request_id: str) -> Result:
        ...

The context records each fact and parameter that the rule read. The engine stores that record with the
determination (specification 3.9 `inputs_snapshot`). That record gives two things for free:

- lineage: each determination points to the fact versions behind it (IC-4);
- re-evaluation: when a fact changes, the engine finds the determinations that read it (F-4).

A fact that is absent, or a `Tri` fact that is `Unknown`, makes the outcome `indeterminate` (DT-1).
A rule does not write that logic: `ctx.fact(...)` raises `MissingFact`, and `evaluate` turns it into
an `indeterminate` result that names the missing fact.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Literal, Protocol

INDETERMINATE = "indeterminate"
UNKNOWN = "Unknown"  # the third value of the `Tri` type (specification 0.3)
_NO_DEFAULT = object()


@dataclass(frozen=True)
class Result:
    """What a rule decided. `outcome` is a code from the rule's own list of outcomes."""

    outcome: str
    details: Mapping[str, Any] = field(default_factory=dict)  # derived values, for example {"rate_spread": "1.500"}
    rationale: str = ""  # one or two sentences, for the file and the screen
    cites: tuple[str, ...] = ()  # the governing paragraphs, for example ("12 CFR 1026.3(a)(1)",)
    missing_facts: tuple[str, ...] = ()  # "entity:id:attribute" needed to resolve the outcome or a pending detail


class MissingFact(Exception):
    """A rule needs a fact that is absent or `Unknown`."""

    def __init__(self, entity: str, entity_id: str, attribute: str):
        super().__init__(f"{entity}:{entity_id}:{attribute}")
        self.reference = f"{entity}:{entity_id}:{attribute}"


class Source(Protocol):
    """Where a context gets its data. The engine has a database source; tests use `DictSource`."""

    def fact(self, entity: str, entity_id: str, attribute: str) -> tuple[Any, str] | None:
        """Return (value, fact version ID), or None when no current fact exists."""

    def children(self, parent_entity: str, parent_id: str, child_entity: str) -> Sequence[str]:
        """Return the IDs of the child rows, in a stable order."""

    def parent(self, entity: str, entity_id: str, parent_entity: str) -> str | None:
        """Return the ID of the parent row."""

    def param(self, name: str, as_of: date) -> tuple[Any, str] | None:
        """Return (value, parameter version ID) of the parameter in effect on the date."""

    def outcome(self, rule_id: str, subject_id: str) -> Result | None:
        """Return the current result of an earlier rule for a subject."""


class RuleContext:
    """The only door through which a rule reads data. It records what the rule read."""

    def __init__(
        self,
        source: Source,
        as_of: date,
        *,
        parameter_reads: list[dict[str, str | None]] | None = None,
        setting_reads: list | None = None,
    ):
        self._source = source
        self.as_of = as_of
        self.facts_read: dict[str, str] = {}  # "entity:id:attribute" -> fact version ID
        self.params_read: dict[str, str] = {}  # parameter name -> parameter version ID
        self.parameter_reads = parameter_reads if parameter_reads is not None else []
        self.setting_reads = setting_reads if setting_reads is not None else []
        self.outcomes_read: dict[str, str] = {}  # "rule_id:subject_id" -> outcome

    def fact(self, entity: str, entity_id: str, attribute: str, default: Any = _NO_DEFAULT) -> Any:
        """Return the current value of a fact.

        Without `default`: an absent fact or an `Unknown` value raises `MissingFact`.
        With `default`: an absent fact returns the default; an `Unknown` value is returned as it is.
        """
        found = self._source.fact(entity, entity_id, attribute)
        if found is None:
            if default is _NO_DEFAULT:
                raise MissingFact(entity, entity_id, attribute)
            return default
        value, version = found
        self.facts_read[f"{entity}:{entity_id}:{attribute}"] = version
        if value == UNKNOWN and default is _NO_DEFAULT:
            raise MissingFact(entity, entity_id, attribute)
        return value

    def children(self, parent_entity: str, parent_id: str, child_entity: str) -> list[str]:
        return list(self._source.children(parent_entity, parent_id, child_entity))

    def parent(self, entity: str, entity_id: str, parent_entity: str) -> str:
        found = self._source.parent(entity, entity_id, parent_entity)
        if found is None:
            raise MissingFact(entity, entity_id, f"parent:{parent_entity}")
        return found

    def param(self, name: str, *, as_of: date | None = None) -> Any:
        """Return the value of a regulatory or institution parameter in effect on `as_of`."""
        selected_date = as_of if as_of is not None else self.as_of
        found = self._source.param(name, selected_date)
        self.parameter_reads.append(
            {"name": name, "as_of": selected_date.isoformat(), "version": str(found[1]) if found is not None else None}
        )
        if found is None:
            raise MissingFact("parameter", name, "value")
        value, version = found
        self.params_read[name] = version
        return value

    def dated(self, as_of: date) -> RuleContext:
        """Create a dated context that shares the exact parameter-read record."""
        return RuleContext(self._source, as_of, parameter_reads=self.parameter_reads, setting_reads=self.setting_reads)

    def setting(self, key: str, *, unit: str, selector: str, value_type: str, as_of: date | None = None):
        """Return the matched typed release row, or None when it cannot be established.

        The returned row includes its release and row identity. `setting_reads` retains the successful
        selections for the caller; persisting them in determination history is a separate integration.
        """
        lookup = getattr(self._source, "setting", None)
        selected = (
            lookup(key, as_of if as_of is not None else self.as_of, unit=unit, selector=selector, value_type=value_type)
            if lookup
            else None
        )
        if selected is not None:
            self.setting_reads.append(selected)
        return selected

    def approved_local_parameter(self, name: str, baseline):
        """Select an independently approved native value when the source can verify it."""
        lookup = getattr(self._source, "approved_local_parameter", None)
        return lookup(name, self.as_of, baseline) if lookup else None

    def policy_adoption(self, key: str, *, unit: str, selector: str, value_type: str, as_of: date | None = None):
        """Return proved policy adoption or review when the source cannot establish it."""
        from los.suite_data import PolicyAdoption

        lookup = getattr(self._source, "policy_adoption", None)
        try:
            value = (
                lookup(
                    key, as_of if as_of is not None else self.as_of, unit=unit, selector=selector, value_type=value_type
                )
                if lookup
                else None
            )
            return (
                value
                if isinstance(value, PolicyAdoption) and value.status in ("active", "before_adoption", "review")
                else PolicyAdoption("review")
            )
        except Exception:  # noqa: BLE001 - failed source cannot establish adoption
            return PolicyAdoption("review")

    def verified_ybs_owner_inventory(self, request_id: str):
        """Return a verified booked owner inventory when the source supports it."""
        lookup = getattr(self._source, "verified_ybs_owner_inventory", None)
        return lookup(request_id, self.as_of) if lookup else None

    def reclassification_event(self, request_id: str, record_id: str) -> dict[str, str] | None:
        """Find a verified HVCRE act, if supported by the source."""
        lookup = getattr(self._source, "reclassification_event", None)
        return lookup(request_id, record_id) if lookup else None

    def mla_draft_events(self, app: str, request: str) -> list[dict]:
        """Read explicitly simulated events where the source supports this draft."""
        lookup = getattr(self._source, "mla_draft_events", None)
        return lookup(app, request, self.as_of) if lookup else []

    def respa_executed_amount(self, request_id: str) -> dict | None:
        """Read the exact immutable executed amount where the source supports it."""
        lookup = getattr(self._source, "respa_executed_amount", None)
        return lookup(request_id, self.as_of) if lookup else None

    def matched_release(self) -> str | None:
        """Return the release bound to this source only when the checkout matches."""
        lookup = getattr(self._source, "matched_release", None)
        return lookup() if lookup else None

    def binding_status(self) -> Literal["legacy", "matched", "review"]:
        """Separate unbound historical sources from a failed active release.

        A matched lock alone does not verify any setting: use `setting` for the selected row.
        """
        lookup = getattr(self._source, "binding_status", None)
        if lookup is None:
            return (
                "review" if hasattr(self._source, "matched_release") or hasattr(self._source, "setting") else "legacy"
            )
        try:
            value = lookup()
        except Exception:  # noqa: BLE001 - a source that cannot establish the binding must hold
            return "review"
        return value if value in ("legacy", "matched", "review") else "review"

    def national_baseline_status(self, name: str, rate_date: date) -> str:
        """Check the selected annual baseline, or retain an unbound legacy source."""
        lookup = getattr(self._source, "national_baseline_status", None)
        reads = [item for item in self.parameter_reads if item["name"] == name]
        return lookup(name, rate_date, reads[-1]) if lookup and reads else "legacy"

    def hpml_apor_matches(
        self, rate_type: str, months: int, rate_date: date, term: int, table_date: date, apor: Any
    ) -> bool:
        """Verify the selected APOR against the local comparable product table."""
        lookup = getattr(self._source, "hpml_apor_matches", None)
        return bool(lookup and lookup(rate_type, months, rate_date, term, table_date, apor))

    def documented_request_fact(self, request_id: str, attribute: str, value: dict) -> bool:
        """Check saved document, scope, date and actor against this exact fact version."""
        version = self.facts_read.get(f"credit_request:{request_id}:{attribute}")
        lookup = getattr(self._source, "documented_request_fact", None)
        return bool(version is not None and lookup and lookup(request_id, attribute, version, value))

    def request_document_linked(self, request_id: str, document_id: str, attribute: str) -> bool:
        lookup = getattr(self._source, "request_document_linked", None)
        return bool(lookup and lookup(request_id, document_id, attribute, self.as_of))

    def flood_order_evidence(self, request_id: str, building_id: str, form_id: str) -> dict | None:
        """Read current observed evidence for this exact request, building, form and evaluation day."""
        lookup = getattr(self._source, "flood_order_evidence", None)
        return lookup(request_id, building_id, form_id, self.as_of) if lookup else None

    def flood_completion_date(self, request_id: str, building_id: str, form_id: str) -> date | None:
        lookup = getattr(self._source, "flood_completion_date", None)
        return lookup(request_id, building_id, form_id, self.as_of) if lookup else None

    def raw_outcome(self, rule_id: str, subject_id: str) -> Result:
        """Read the current factual rule outcome without an override."""
        lookup = getattr(self._source, "raw_outcome", self._source.outcome)
        found = lookup(rule_id, subject_id) or Result(INDETERMINATE)
        self.outcomes_read[f"{rule_id}:{subject_id}"] = found.outcome
        return found

    def outcome(self, rule_id: str, subject_id: str) -> Result:
        """Return the result of an earlier rule. An absent result counts as `indeterminate`."""
        found = self._source.outcome(rule_id, subject_id) or Result(INDETERMINATE)
        self.outcomes_read[f"{rule_id}:{subject_id}"] = found.outcome
        return found

    @classmethod
    def for_test(
        cls,
        *,
        as_of: date = date(2027, 3, 1),
        facts: Mapping[tuple[str, str], Mapping[str, Any]] | None = None,
        children: Mapping[tuple[str, str, str], Sequence[str]] | None = None,
        parents: Mapping[tuple[str, str, str], str] | None = None,
        params: Mapping[str, Any] | None = None,
        outcomes: Mapping[tuple[str, str], Result | str] | None = None,
    ) -> RuleContext:
        """Build a context from plain dictionaries. No database is needed.

        facts:    {("credit_request", "CR1"): {"credit_form": "closed_end"}}
        children: {("credit_request", "CR1", "purpose_allocation"): ["PA1", "PA2"]}
        parents:  {("credit_request", "CR1", "application"): "APP1"}
        params:   {"hpml_spread_first_lien_conforming": Decimal("1.5")}
        outcomes: {("AR-01", "CR1"): "consumer"}   (a text is a Result with only an outcome)
        """
        return cls(DictSource(facts or {}, children or {}, parents or {}, params or {}, outcomes or {}), as_of)


class DictSource:
    """A `Source` over dictionaries, for unit tests. See `RuleContext.for_test` for the shapes."""

    def __init__(self, facts, children, parents, params, outcomes):
        self._facts, self._children, self._parents = facts, children, parents
        self._params, self._outcomes = params, outcomes

    def fact(self, entity, entity_id, attribute):
        row = self._facts.get((entity, entity_id), {})
        return (row[attribute], f"test:{entity}:{entity_id}:{attribute}") if attribute in row else None

    def children(self, parent_entity, parent_id, child_entity):
        return self._children.get((parent_entity, parent_id, child_entity), ())

    def parent(self, entity, entity_id, parent_entity):
        return self._parents.get((entity, entity_id, parent_entity))

    def param(self, name, as_of):
        return (self._params[name], f"test:{name}") if name in self._params else None

    def outcome(self, rule_id, subject_id):
        found = self._outcomes.get((rule_id, subject_id))
        return Result(found) if isinstance(found, str) else found


RuleFunction = Callable[[RuleContext, str], Result]


@dataclass(frozen=True)
class RuleInfo:
    rule_id: str
    subject: str  # the entity that the rule classifies: application, credit_request, collateral, ...
    depends_on: tuple[str, ...]  # rules whose outcome this rule reads; the engine runs them first
    version: str
    function: RuleFunction
    outcomes: tuple[str, ...] = ()


# {rule ID: RuleInfo}. The engine runs the rules in dependency order.
RULES: dict[str, RuleInfo] = {}


def rule(
    rule_id: str, *, subject: str, depends_on: tuple[str, ...] = (), version: str = "1", outcomes: tuple[str, ...] = ()
) -> Callable[[RuleFunction], RuleFunction]:
    """Register a rule function. Raise the version when the logic changes."""

    def register(function: RuleFunction) -> RuleFunction:
        if rule_id in RULES and RULES[rule_id].function.__qualname__ != function.__qualname__:
            raise ValueError(f"two functions claim rule {rule_id}")
        RULES[rule_id] = RuleInfo(rule_id, subject, tuple(depends_on), version, function, outcomes)
        return function

    return register


def evaluate(rule_id: str, ctx: RuleContext, subject_id: str) -> Result:
    """Run one rule. A missing fact gives `indeterminate` with the name of the fact (DT-1)."""
    try:
        return RULES[rule_id].function(ctx, subject_id)
    except MissingFact as missing:
        return Result(
            INDETERMINATE,
            rationale=f"The rule cannot decide: {missing.reference} is not known.",
            missing_facts=(missing.reference,),
        )

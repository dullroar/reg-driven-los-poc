"""The rule engine: run the rules in order, store the determinations, run again when a fact changes (F-4).

`run_rules` runs each rule for each subject of one application, in the order of `rule_order`. It stores
a determination only when the result is different from the current one. A change of a fact calls
`run_rules` again for each application that relied on the fact. The engine runs the rules that `RULES`
holds. A rule is pure, so the engine writes the derived facts that a result sets (`_FACT_WRITERS`).
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from contextlib import contextmanager
from graphlib import CycleError, TopologicalSorter

import los.rules  # noqa: F401 - the import registers the rule modules in RULES
from los.errors import FactError
from los.facts import Fact
from los.rules import determinations
from los.rules.base import INDETERMINATE, RULES, Result, RuleContext, evaluate
from los.rules.flood_escrow_projection import current_escrow_forms, escrow_join, link_escrow
from los.rules.respa_transaction import SCOPE_INPUTS as _RESPA_TRANSACTION_INPUTS
from los.rules.sources import DatabaseSource
from los.runtime import Runtime, on_startup
from los.services.facts import application_of
from los.spec import implements
from los.types import UNKNOWN
from los.workflow.events import Event, on_event, record_event
from los.workflow.tasks import RESOLVE_KIND as TASK_KIND
from los.workflow.tasks import close_tasks, open_task

CHANGED_EVENT = "determinations_changed"
FACT_CHANGED_EVENT = "EV-19"

# A first optional fact has no version ID in an earlier result. When recorded, it can replace a
# legacy collateral fallback or change the amount and building identity for all links of a request.
_FLOOD_SCOPE_INPUTS = {
    ("collateral", "association_paid_flood_policy"),
    ("credit_request", "flood_escrow_payment_status"),
    ("credit_request", "flood_escrow_transaction_date"),
    ("credit_request", "home_equity_line"),
    ("credit_request", "outstanding_principal_balance"),
    ("insurance_policy", "building_allocations"),
    ("insurance_policy", "building_coverage"),
    ("insurance_policy", "coverage_type"),
    ("insurance_policy", "effective_date"),
    ("insurance_policy", "expiry_date"),
    ("insurance_policy", "flood_escrow_association_provider"),
    ("insurance_policy", "flood_escrow_common_expense"),
    ("insurance_policy", "policy_kind"),
    ("insurance_policy", "private_policy_basis"),
    ("structure", "flood_detached_personal_use"),
    ("structure", "physical_building_id"),
    ("structure", "residential_units"),
    ("structure", "structure_kind"),
    ("flood_determination", "structure_id"),
}

# A first exemption claim has no prior version ID. Positive cash-rental evidence can decide the exemption
# while a missing sale-of-real-estate fact is still the first reported dependency.
_APPRAISAL_SCOPE_INPUTS = {
    ("collateral_link", "appraisal_exemption_claimed"),
    ("repayment_source", "depends_on_cash_rental_of_real_estate"),
}

# First values on an attested linked property can also invalidate its scope.
_RESPA_PROPERTY_INPUTS = {
    ("collateral", "collateral_type"),
    ("collateral", "state"),
    ("collateral", "has_structure"),
    ("collateral", "residential_units"),
    ("collateral", "cooperative_unit"),
    ("collateral", "attached_to_real_property"),
    ("collateral_link", "lien_position"),
}
_RESPA_ATTESTATIONS = {
    ("credit_request", "respa_property_basis"),
    ("credit_request", "respa_transaction_basis"),
    ("credit_request", "respa_lender_basis"),
}

# An application that a run is working on, for each runtime: a fact that the run itself derives does
# not start a second run inside the first.
_RUNNING: set[tuple[int, str]] = set()

# A new structure's initial facts are one intake action, not separate building identities.
_INITIAL_STRUCTURES: set[tuple[int, str]] = set()


@contextmanager
def initial_structure_facts(rt: Runtime, structure_id: str) -> Iterator[None]:
    """Defer assessment until the caller has written the new structure's complete initial facts."""
    key = (id(rt), structure_id)
    _INITIAL_STRUCTURES.add(key)
    try:
        yield
    finally:
        _INITIAL_STRUCTURES.discard(key)


_GUARANTEE_WRITES: set[tuple[int, str]] = set()


@contextmanager
def guarantee_facts(rt: Runtime, enhancement_id: str) -> Iterator[None]:
    """Defer rule assessment until the complete guarantee revision is recorded."""
    key = (id(rt), enhancement_id)
    _GUARANTEE_WRITES.add(key)
    try:
        yield
    finally:
        _GUARANTEE_WRITES.discard(key)


# A change of one determination: (rule ID, subject ID, old outcome or None, new outcome).
Change = tuple[str, str, str | None, str]


def rule_order() -> list[str]:
    """Return the rule IDs in an order where each rule follows the rules it depends on.

    A cycle or an unknown dependency is a program error: it raises `ValueError`.
    """
    graph: dict[str, set[str]] = {}
    for rule_id, info in RULES.items():
        for dependency in info.depends_on:
            if dependency not in RULES:
                raise ValueError(f"The rule {rule_id} depends on {dependency}, which is not registered.")
        graph[rule_id] = set(info.depends_on)
    sorter = TopologicalSorter(graph)
    try:
        sorter.prepare()
    except CycleError as error:
        raise ValueError(f"The rules have a dependency cycle: {error.args[1]}") from error
    order: list[str] = []
    while sorter.is_active():
        ready = sorted(sorter.get_ready())  # ID order inside a level, so the result is stable
        order.extend(ready)
        sorter.done(*ready)
    return order


def _ids(rt: Runtime, sql: str, *args: str) -> list[str]:
    return [row[0] for row in rt.conn.execute(sql, args).fetchall()]


def subjects(rt: Runtime, application_id: str, subject_entity: str) -> list[str]:
    """Return the IDs of the rows of one entity that belong to the application, in ID order.

    The entities are: the application, its credit requests, the collaterals that its credit requests
    link to, and the collateral links. Any other entity gives an empty list.
    """
    requests = "SELECT id FROM credit_request WHERE application_id = ?"
    if subject_entity == "application":
        return [application_id] if _ids(rt, "SELECT id FROM application WHERE id = ?", application_id) else []
    if subject_entity == "credit_request":
        return _ids(rt, f"{requests} ORDER BY rowid", application_id)
    if subject_entity == "collateral_link":
        return _ids(
            rt, f"SELECT id FROM collateral_link WHERE credit_request_id IN ({requests}) ORDER BY rowid", application_id
        )
    if subject_entity == "collateral":
        return _ids(
            rt,
            f"SELECT collateral_id FROM collateral_link WHERE credit_request_id IN ({requests})"
            " GROUP BY collateral_id ORDER BY MIN(rowid)",
            application_id,
        )
    return []


def _dump(value: object) -> str:
    return json.dumps(value, sort_keys=True, default=str)


def _differs(old: determinations.Determination | None, new: Result, ctx: RuleContext, version: str) -> bool:
    if old is None:
        return True
    return (
        old.outcome != new.outcome
        or old.rule_version != version
        or _dump(old.details) != _dump(dict(new.details))
        or old.missing_facts != tuple(new.missing_facts)
        or old.facts_read != ctx.facts_read
        or old.params_read != ctx.params_read
        or old.outcomes_read != ctx.outcomes_read
    )


def _value(rt: Runtime, entity: str, entity_id: str, attribute: str) -> object:
    found = rt.store.get(entity, entity_id, attribute)
    return None if found is None or found.value in ("", UNKNOWN) else found.value


def _describe(rt: Runtime, entity: str, entity_id: str) -> str:
    """Return a description of a row for a person. It never holds the ID of the row."""
    if entity == "party":
        return str(_value(rt, "party", entity_id, "legal_name") or "a party with no recorded name")
    if entity == "application_party":
        row = rt.conn.execute("SELECT party_id FROM application_party WHERE id = ?", (entity_id,)).fetchone()
        return _describe(rt, "party", row["party_id"]) if row else "a party of the application"
    if entity == "collateral_link":
        row = rt.conn.execute("SELECT collateral_id FROM collateral_link WHERE id = ?", (entity_id,)).fetchone()
        return _describe(rt, "collateral", row["collateral_id"]) if row else "a collateral of the application"
    if entity == "collateral":
        code = _value(rt, "collateral", entity_id, "collateral_type")
        labels = {c.code: c.label for c in rt.catalog.codes("CollateralType")}
        text = f"the collateral ({labels.get(code, 'type not recorded')})"
        state = _value(rt, "collateral", entity_id, "state")
        return f"{text} in {state}" if state else text
    if entity == "credit_request":
        amount = _value(rt, "credit_request", entity_id, "requested_amount")
        return f"the credit request of {amount}" if amount else "the credit request"
    return f"the {entity.replace('_', ' ')}"


def _describe_missing(rt: Runtime, path: str) -> str:
    """Return the text for one missing fact path, "entity:id:attribute"."""
    entity, _, rest = path.partition(":")
    if entity == "determination":
        return f"the result of {rest.partition(':')[0]}"
    entity_id, _, attribute = rest.partition(":")
    if entity == "parameter":
        return f"the parameter {entity_id.replace('_', ' ')}"
    try:
        label = rt.catalog.attribute(entity, attribute).label
    except KeyError:
        # Not an attribute of the catalog, for example "primary_obligor" or "child:pricing_terms".
        label = attribute.rpartition(":")[2].replace("_", " ")
    return f"{label} of {_describe(rt, entity, entity_id)}"


def _sync_task(rt: Runtime, application_id: str, rule_id: str, subject_id: str, result: Result) -> None:
    ref = f"{rule_id}:{subject_id}"
    if rule_id == "AR-01" and result.details.get("analysis_stale") is True:
        changes = result.details.get("allocation_changes") or {}
        labels = {"amount": "amount", "purpose_class": "purpose category", "use_of_proceeds": "use of proceeds"}
        fields = sorted({labels.get(item.get("attribute"), "allocation fact") for item in changes.get("fields", [])})
        if changes.get("added"):
            fields.append("added allocation")
        if changes.get("removed"):
            fields.append("removed allocation")
        if changes.get("provenance_missing"):
            fields.append("prior allocation evidence is unavailable")
        description = ", ".join(fields) if fields else "allocation source versions"
        close_tasks(rt, application_id, TASK_KIND, ref, reason="A purpose review is required.")
        prefix = "Purpose analysis needs review" if changes.get("provenance_missing") else "Purpose allocation changed"
        open_task(
            rt,
            application_id,
            "review_purpose_analysis",
            f"{prefix} ({description}). Confirm or replace the analysis for credit request {subject_id}.",
            spec_id="AR-01",
            ref=ref,
        )
        return
    if rule_id == "AR-01" and result.details.get("analysis_status") == "current":
        close_tasks(
            rt, application_id, "review_purpose_analysis", ref, reason="The purpose analysis was confirmed or replaced."
        )
    if result.outcome == INDETERMINATE:
        if rule_id == "AR-18":
            from los.deadlines.score_closure import score_task_ended

            if score_task_ended(rt, application_id, subject_id):
                close_tasks(rt, application_id, TASK_KIND, ref, reason="The request no longer needs a pricing notice.")
                return
        missing = "; ".join(_describe_missing(rt, path) for path in result.missing_facts) or "unknown"
        subject = _describe(rt, RULES[rule_id].subject, subject_id)
        open_task(
            rt,
            application_id,
            TASK_KIND,
            f"Resolve {rule_id} for {subject}. Missing: {missing}.",
            spec_id="DT-1",
            ref=ref,
        )
    else:
        close_tasks(rt, application_id, TASK_KIND, ref, reason=f"{rule_id} has the outcome {result.outcome}.")


@on_event("EV-11")
@on_event("EV-12")
@on_event("committee_decision_made")
def _sync_score_tasks_after_action(rt: Runtime, event: Event) -> None:
    """A send, withdrawal or reversal can change the work even when AR-18 did not change."""
    from los.deadlines.ended_duties import lifecycle
    from los.deadlines.score_closure import score_task_ended

    application_id = event.application_id
    state = lifecycle(rt, application_id)
    reversal = state.epoch is not None and state.epoch.event_id == event.event_id
    if not reversal and state.terminal not in ("denied", "withdrawn"):
        return
    for request_id in subjects(rt, application_id, "credit_request"):
        if score_task_ended(rt, application_id, request_id, state):
            close_tasks(
                rt,
                application_id,
                TASK_KIND,
                f"AR-18:{request_id}",
                reason="The request no longer needs a pricing notice.",
            )
        elif reversal:
            current = determinations.current(rt.conn, "AR-18", request_id)
            outcome = determinations.effective_outcome(rt.conn, "AR-18", request_id)
            if current is not None and outcome == INDETERMINATE:
                _sync_task(
                    rt, application_id, "AR-18", request_id, Result(INDETERMINATE, missing_facts=current.missing_facts)
                )


def _write_escrow_fact(rt: Runtime, form: str, attribute: str, value: object, by: str) -> None:
    previous = rt.store.get("flood_determination", form, attribute)
    if previous is not None and previous.value == value:
        return
    rt.store.set(
        "flood_determination",
        form,
        attribute,
        value,
        source="system_derived",
        verification_status="derived",
        collected_by=by,
        change_reason="The AR-16 result changed.",
    )


@implements("AR-16", "164")
def refresh_flood_escrow(rt: Runtime, collateral_link_id: str, by: str) -> None:
    """Project each current form from every related link's original scoped result."""
    row = rt.conn.execute("SELECT collateral_id FROM collateral_link WHERE id = ?", (collateral_link_id,)).fetchone()
    if row is None:
        return
    collateral_id = row["collateral_id"]
    links = rt.conn.execute(
        "SELECT id, credit_request_id FROM collateral_link WHERE collateral_id = ? ORDER BY rowid", (collateral_id,)
    ).fetchall()
    results = [
        (item, link_escrow(item, link["credit_request_id"], collateral_id))
        for link in links
        if (item := determinations.current(rt.conn, "AR-16", link["id"])) is not None
    ]
    # A missing result for a link is different from a completed result of no duty.
    missing_link = len(links) != len(results)
    forms = _ids(rt, "SELECT id FROM flood_determination WHERE collateral_id = ? ORDER BY rowid", collateral_id)
    _, latest_forms = current_escrow_forms(rt, collateral_id)
    current_forms = latest_forms or set()
    open_scope = missing_link or any(projection.required == UNKNOWN for _, projection in results)
    for form in forms:
        if form not in current_forms:
            # Do not reuse an earlier decided fact when the current form is unresolved.
            if open_scope and rt.store.get("flood_determination", form, "escrow_required") is not None:
                _write_escrow_fact(rt, form, "escrow_required", UNKNOWN, by)
            continue
        entries: dict[str, dict] = {}
        states: list[bool | str] = [UNKNOWN] if missing_link else []
        for item, projection in results:
            scoped = [p for p in projection.policy_results if p.get("determination_id") == form]
            if scoped:
                for entry in scoped:
                    entries[_dump(entry)] = entry
                    reported = entry.get("escrow_required")
                    states.append(reported if isinstance(reported, bool) else UNKNOWN)
                continue
            buildings = item.details.get("local_buildings") or ()
            belongs = [building for building in buildings if building.get("determination_id") == form]
            if belongs:
                if all(building.get("status") in {"exempt", "not_in_sfha", "in_sfha_no_nfip"} for building in belongs):
                    states.append(False)
                else:
                    states.append(projection.required)
            elif projection.required == UNKNOWN:
                states.append(UNKNOWN)
            elif not buildings and len(current_forms) == 1:
                states.append(projection.required)  # persisted one-building result before scoped projections
        value = escrow_join(states or [UNKNOWN])
        evidence = [entries[key] for key in sorted(entries)]
        bases = {tuple(p.get("exception_bases", ())) or ("none",) for p in evidence}
        uniform = next(iter(bases)) if len(bases) == 1 else ()
        code = uniform[0] if len(uniform) == 1 and value != UNKNOWN else UNKNOWN
        if not evidence and value is False:
            code = "none"
        _write_escrow_fact(rt, form, "escrow_required", value, by)
        _write_escrow_fact(rt, form, "escrow_exception_basis", code, by)
        _write_escrow_fact(rt, form, "escrow_exception_bases", evidence, by)


# Rule ID -> the function that writes the derived facts of a new determination: (runtime, subject ID, user).
_FACT_WRITERS = {"AR-16": refresh_flood_escrow}


def run_rules(
    rt: Runtime, application_id: str, *, by: str = "system", only: tuple[str, str] | None = None
) -> list[Change]:
    """Run each rule for each subject of the application and store the results that changed.

    Return the changes. When there is a change, record one `determinations_changed` event.
    """
    if not _ids(rt, "SELECT id FROM application WHERE id = ?", application_id):
        raise FactError(f"The application '{application_id}' does not exist.")
    changes: list[Change] = []
    hpml_history = []
    as_of = rt.clock.today()
    for rule_id in rule_order():
        if only is not None and rule_id != only[0]:
            continue
        info = RULES[rule_id]
        for subject_id in subjects(rt, application_id, info.subject):
            if only is not None and subject_id != only[1]:
                continue
            ctx = RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), as_of)
            result = evaluate(rule_id, ctx, subject_id)
            old = determinations.current(rt.conn, rule_id, subject_id)
            from los.params import release_evidence

            bundle, status, reads = release_evidence(rt.conn, ctx.parameter_reads)
            previous = (
                rt.conn.execute(
                    "SELECT bundle_id, status, reads_json FROM rdd_determination_history WHERE determination_id = ?",
                    (old.determination_id,),
                ).fetchone()
                if old is not None
                else None
            )

            def selections(items):
                return [(item["name"], item["version"]) for item in items]

            same_history = (
                previous is not None
                and previous[0] == bundle
                and previous[1] == status
                and selections(json.loads(previous[2])) == selections(reads)
            )
            if same_history and not _differs(old, result, ctx, info.version):
                continue
            determination_id = determinations.store(rt.conn, rule_id, subject_id, result, ctx, rt.clock)
            if rule_id == "AR-05":
                hpml_history.append(
                    {
                        "request_id": subject_id,
                        "determination_id": determination_id,
                        "previous_determination_id": old.determination_id if old else None,
                        "previous_appraisal_required": old.details.get("appraisal_required") if old else None,
                        "appraisal_required": result.details.get("appraisal_required"),
                        "previous_outcome": old.outcome if old else None,
                        "outcome": result.outcome,
                    }
                )
            changes.append((rule_id, subject_id, old.outcome if old else None, result.outcome))
            _sync_task(rt, application_id, rule_id, subject_id, result)
    # After all the rules, so that a writer sees the new result of each subject. Before the event, so that
    # a listener of the event reads the new facts.
    for rule_id, subject_id, _old, _new in changes:
        if rule_id in _FACT_WRITERS:
            _FACT_WRITERS[rule_id](rt, subject_id, by)
    if changes:
        record_event(
            rt,
            application_id,
            CHANGED_EVENT,
            by=by,
            payload={
                "changes": [
                    {"rule_id": rule_id, "subject_id": subject_id, "old": old, "new": new}
                    for rule_id, subject_id, old, new in changes
                ],
                "hpml_history": hpml_history,
            },
        )
    return changes


# -- F-4: a changed fact starts a new run -------------------------------------------------------------


def _fact_key(fact: Fact) -> str:
    return f"{fact.entity}:{fact.entity_id}:{fact.attribute}"


def _applications_of(rt: Runtime, entity: str, entity_id: str) -> set[str]:
    """Return the applications that a subject row belongs to."""
    requests = "SELECT application_id FROM credit_request WHERE id = ?"
    if entity == "application":
        return {entity_id}
    if entity == "credit_request":
        return set(_ids(rt, requests, entity_id))
    if entity == "collateral_link":
        return set(
            _ids(
                rt,
                "SELECT application_id FROM credit_request WHERE id IN"
                " (SELECT credit_request_id FROM collateral_link WHERE id = ?)",
                entity_id,
            )
        )
    if entity == "collateral":
        return set(
            _ids(
                rt,
                "SELECT application_id FROM credit_request WHERE id IN"
                " (SELECT credit_request_id FROM collateral_link WHERE collateral_id = ?)",
                entity_id,
            )
        )
    return set()


def _reliant(rt: Runtime, key: str) -> dict[str, list[determinations.Determination]]:
    """Return {application: current determinations that name the fact in facts_read or missing_facts}."""
    needle = json.dumps(key)
    rows = rt.conn.execute(
        "SELECT rule_id, subject_id FROM determination WHERE superseded_at IS NULL"
        " AND (instr(facts_read, ?) > 0 OR instr(missing_facts, ?) > 0) ORDER BY determination_id",
        (needle, needle),
    ).fetchall()
    found: dict[str, list[determinations.Determination]] = {}
    for row in rows:
        determination = determinations.current(rt.conn, row["rule_id"], row["subject_id"])
        if determination is None:
            continue
        for application_id in sorted(_applications_of(rt, determination.subject_entity, determination.subject_id)):
            found.setdefault(application_id, []).append(determination)
    return found


@implements("F-4", "030")
def on_fact_change(rt: Runtime, old: Fact | None, new: Fact) -> None:
    """Run the rules again for each application that relied on the fact. Record EV-19 for a changed value."""
    if old is None and new.entity == "structure" and (id(rt), new.entity_id) in _INITIAL_STRUCTURES:
        return
    if new.entity == "credit_enhancement" and (id(rt), new.entity_id) in _GUARANTEE_WRITES:
        return
    if (new.entity, new.attribute) == ("loan", "consummated_at"):
        row = rt.conn.execute(
            "SELECT c.id, c.application_id FROM loan l JOIN credit_request c ON c.id = l.credit_request_id "
            "WHERE l.id = ?",
            (new.entity_id,),
        ).fetchone()
        if row is not None:
            prior = determinations.current(rt.conn, "AR-14", row["id"])
            if prior is not None and prior.subject_entity == "credit_request":
                key = _fact_key(new)
                if old is not None and key in prior.facts_read:
                    record_event(
                        rt,
                        row["application_id"],
                        FACT_CHANGED_EVENT,
                        by=new.collected_by,
                        payload={
                            "fact": key,
                            "old_fact_id": old.fact_id,
                            "new_fact_id": new.fact_id,
                            "determinations": [
                                {
                                    "rule_id": "AR-14",
                                    "subject_id": row["id"],
                                    "determination_id": prior.determination_id,
                                }
                            ],
                        },
                    )
                run_rules(rt, row["application_id"], by=new.collected_by, only=("AR-14", row["id"]))
        return
    key = _fact_key(new)
    applications = _reliant(rt, key)
    facet = (new.entity, new.attribute)
    if (
        facet in _FLOOD_SCOPE_INPUTS
        or new.entity == "structure"
        or facet in _APPRAISAL_SCOPE_INPUTS
        or facet in _RESPA_ATTESTATIONS
        or (new.entity == "purpose_allocation" and new.attribute in {"amount", "purpose_class", "use_of_proceeds"})
    ):
        for application_id in application_of(rt, new.entity, new.entity_id):
            applications.setdefault(application_id, [])
    if (
        new.entity == "credit_request"
        and new.attribute in {"credit_form", "requested_amount", "term_months", "payment_frequency"}
    ) or facet == ("party", "party_kind"):
        for application_id in application_of(rt, new.entity, new.entity_id):
            if any(
                determinations.current(rt.conn, "AR-21", request) is not None
                for request in subjects(rt, application_id, "credit_request")
            ):
                applications.setdefault(application_id, [])
    if facet in _RESPA_PROPERTY_INPUTS:
        for application_id in application_of(rt, new.entity, new.entity_id):
            if any(
                determinations.current(rt.conn, "AR-21", request) is not None
                for request in subjects(rt, application_id, "credit_request")
            ):
                applications.setdefault(application_id, [])
            if any(
                rt.store.get("credit_request", request, "respa_property_basis") is not None
                for request in subjects(rt, application_id, "credit_request")
            ):
                # A first material property fact can invalidate an attestation
                # even though it supplied no version to the previous result.
                applications.setdefault(application_id, [])
    if new.entity == "credit_request" and new.attribute in _RESPA_TRANSACTION_INPUTS:
        recorded = rt.store.get("credit_request", new.entity_id, "respa_transaction_basis")
        snapshot = recorded.value.get("scope_snapshot") if recorded and isinstance(recorded.value, dict) else None
        if isinstance(snapshot, dict) and _fact_key(new) in snapshot:
            for application_id in application_of(rt, new.entity, new.entity_id):
                applications.setdefault(application_id, [])
    for application_id, relied in applications.items():
        guard = (id(rt), application_id)
        if guard in _RUNNING:
            continue
        _RUNNING.add(guard)
        try:
            if old is not None and relied:
                record_event(
                    rt,
                    application_id,
                    FACT_CHANGED_EVENT,
                    by=new.collected_by,
                    payload={
                        "fact": key,
                        "old_fact_id": old.fact_id,
                        "new_fact_id": new.fact_id,
                        "determinations": [
                            {"rule_id": d.rule_id, "subject_id": d.subject_id, "determination_id": d.determination_id}
                            for d in relied
                        ],
                    },
                )
            changes = run_rules(rt, application_id)
            if new.entity == "structure" and not changes:
                from los.deadlines.engine import sync

                sync(rt, application_id)
        finally:
            _RUNNING.discard(guard)


@on_startup
@implements("F-4", "030")
def install_listener(rt: Runtime) -> None:
    """Add the engine to the fact store of the runtime, once."""
    if any(getattr(listener, "__name__", "") == "_engine_listener" for listener in rt.store.listeners):
        return

    def _engine_listener(old: Fact | None, new: Fact) -> None:
        on_fact_change(rt, old, new)

    rt.store.listeners.append(_engine_listener)

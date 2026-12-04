---
id: c07-rule-engine
status: done
depends_on: [a09-rules-base, c02-events]
touches:
  - src/los/rules/engine.py
  - tests/rules/test_engine.py
  - docs/spec/issues/c07-rule-engine-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require F-4 030
claimed_by: claude sonnet
claimed_at: "2026-12-04T17:59:56Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Write the rule engine: run the rules in order, store determinations, re-evaluate on a changed fact

The engine runs every rule for one application in dependency order and stores each result with what the rule read. When a fact changes, it finds the determinations that read the fact and runs the rules again (F-4).

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II sections 0.4 (F-4), 3.9, 5 (the dependency diagram), 6.2 (EV-19) and test AT-20.
- `plans/los-poc/architecture.md`: section 9.
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- `src/los/rules/engine.py`: `rule_order() -> list[str]`: a topological order of `RULES` from `depends_on`; a cycle or an unknown dependency is a program error.
- `subjects(rt, application_id, subject_entity) -> list[str]`: the application itself; its credit requests; the collaterals that its credit requests link to; the collateral links; in ID order.
- `run_rules(rt, application_id, *, by="system") -> list[Change]`: for each rule in order and each subject: build a `RuleContext` over `DatabaseSource` with `as_of` = the clock's today, call `evaluate`, and store the result with `determinations.store` only when the outcome, the details or the facts read differ from the current determination. A rule runs after the rules it depends on, so it reads fresh outcomes. Use the effective outcome (an approved override) when a later rule reads an earlier outcome.
- For an `indeterminate` result, open a task (`kind` `resolve_determination`, `ref` = rule and subject, title with the missing facts). Close the task when the result is no longer indeterminate.
- When one or more determinations changed, record one event `determinations_changed` with the list of rule, subject, old and new outcome. The deadline engine listens to it. Do not import `los.deadlines` here.
- F-4: an `@on_startup` hook adds a listener to `rt.store.listeners`. When a fact changes or is set for the first time, find the applications whose current determinations name that fact in `facts_read` or in `missing_facts`. For each: when the fact had an earlier value, record EV-19 (payload: the fact, the determinations that relied on it); then call `run_rules`. Guard against re-entry: a fact that the engine itself derives must not start a second run inside the first. Mark with `@implements("F-4", "030")`.
- Tests with `pytest.mark.spec("F-4")`: the order respects `depends_on`; a second run with no change writes no row and no event; the AT-20 case in small: a credit request whose allocation is agricultural gives AR-03 exempt; change the allocation so that the consumer class has the majority; AR-01 and AR-03 are re-evaluated with no explicit call, EV-19 and `determinations_changed` are on the log, and the old determination rows still exist with `superseded_at` set; an indeterminate result opens one task and a later fact closes it. Do not use the `AT-20` mark.

## Do not change

- `src/los/rules/base.py`, `determinations.py`, `sources.py`.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- a09-rules-base: `RULES`, `evaluate`, `DatabaseSource`, the determination store.
- c02-events: `record_event`, tasks.

## Done when

- The engine works with the rules that exist in your worktree. It must not name a rule ID in its code.
- The gate passes.

## Record

Gate: `python3 scripts/dev.py check && python3 scripts/trace.py require F-4 030`. Result: 845 tests passed; `ok: 2 ID(s) have their markers`. Date: 2026-12-04.

Decisions for later steps:

- `los.rules.engine`: `rule_order()`, `subjects(rt, application_id, subject_entity)`, `run_rules(rt, application_id, *, by="system") -> list[Change]`, `on_fact_change(rt, old, new)`, `install_listener(rt)` (the `@on_startup` hook; tests call it, because the `rt` fixture runs no hooks).
- `Change` is a tuple `(rule_id, subject_id, old_outcome_or_None, new_outcome)`.
- A new determination is stored when the outcome, the rule version, the details, the missing facts, the facts read, the parameters read or the outcomes read differ.
- Event `determinations_changed` payload: `{"changes": [{"rule_id", "subject_id", "old", "new"}]}`. EV-19 payload: `{"fact", "old_fact_id", "new_fact_id", "determinations": [{"rule_id", "subject_id", "determination_id"}]}`. EV-19 holds no fact values.
- Tasks: kind `resolve_determination`, ref `<rule_id>:<subject_id>`, `spec_id` `DT-1`. The engine opens or closes a task only when the determination changed.
- Limit: a rule that reads a missing fact with `default=` records no read. A new child row (for example a new purpose allocation) does not start a re-evaluation until a fact that a determination names changes, or until `run_rules` is called.

## Resume notes

(none)

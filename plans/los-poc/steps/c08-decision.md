---
id: c08-decision
status: done
depends_on: [c03-states, c07-rule-engine]
touches:
  - src/los/workflow/decision.py
  - src/los/workflow/terms.py
  - src/los/controls.py
  - src/los/db/schema/45_decision.sql
  - data/reference/delegations.csv
  - tests/workflow/test_decision.py
  - tests/test_controls.py
  - docs/spec/issues/c08-decision-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require CD-1 CD-2 IC-1 IC-2 199 200
claimed_by: claude sonnet
claimed_at: "2026-12-04T18:05:47Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Write the credit decision with delegated authority, exceptions and separation of duties

The decision record: who decided, under which delegated authority, on which reasons, with which exceptions. The controls of specification section 10 that guard a decision are built here.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II sections 3.11, 6.1 (WF-3), 10 (IC-1, IC-2).
- `docs/institution/decisions.md`: the delegated authorities, if the institution decisions give them.
- `plans/los-poc/architecture.md`: sections 11 and 12.
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- `data/reference/delegations.csv`: rows for the roles `loan_officer`, `underwriter` and `approver` levels of the demonstration users (`data/seed/00-institution/users.csv`): maximum exposure, the weakest risk rating that the role can approve, and if it can approve exceptions. Risk ratings are the integers 1 (best) to 14 on a PD scale; write the scale in a comment line of the module, not in the CSV.
- `src/los/db/schema/45_decision.sql`: `delegation` (loaded from the CSV with a `reference_loader`), `compensating_control` (`control_id`, `application_id`, `duty_pair`, `reason`, `approved_by`, `approved_at`), `term_set` (`term_set_id`, `credit_request_id`, `stage` in `approved`, `executed`, `booked`, `amount`, `rate`, `maturity_date`, `first_payment_date`, `accrual_basis`, `payment_frequency`, `payment_amount`, `recorded_by`, `recorded_at`; rows are never changed).
- `src/los/controls.py`: `who_entered(rt, entity, entity_ids, attributes=None) -> set[user]` from the `collected_by` of the facts; `check_duty_pair(rt, application_id, pair, first_users, second_user)`: when the second user is one of the first users and no `compensating_control` row exists for the pair, raise `ControlError`; `record_compensating_control(...)` needs an approver who is neither of the two. The pairs: `enter_facts_vs_approve`, `order_valuation_vs_decide`, `authorize_vs_release`, `change_payee_vs_release`. Mark with `@implements("IC-2", "CD-2", "200")`.
- `src/los/workflow/terms.py`: `record_terms(rt, credit_request_id, stage, terms, *, by)` and `reconcile(rt, credit_request_id, stage_a, stage_b) -> list[Difference]` (field, value a, value b). The comparison is exact: one basis point of rate is a difference. A later step uses it for the three-way reconciliation.
- `src/los/workflow/decision.py`: `record_decision(rt, application_id, decision, *, by, risk_rating, adverse_reasons=(), standards=(), exceptions=(), counteroffer_terms=None, counteroffer_expires_at=None, applicant_requested_lower_amount=False) -> decision_id`. In order: (1) the decision gate, if a gate `G-03` is registered (look it up in the gate registry at call time; this step does not write it); (2) CD-1: each standard result that is not met needs an exception with compensating factors and an approver, else `ControlError`; (3) IC-2: the decider did not enter the financial facts (`financial_statement`, `income_line`) and did not order the valuation (`valuation` rows), unless a compensating control exists; (4) IC-1: find a `delegation` row for a role of the decider with exposure, risk rating and exception status inside its limits, else `ControlError`; store the row in `authority_basis`; (5) a `deny` or `counteroffer` needs one or more reasons from the code set `DenialReason`, ranked; (6) create the `credit_decision` entity with its facts; for an approval, record the approved terms of each credit request with `record_terms(..., "approved")`; (7) record EV-10; (8) `transition` to `state_for_decision(...)`.
- Exposure for IC-1: the sum of the loan amounts of the application. Read `details["borrower_total"]` of the current AR-15 determination when it exists, and use the larger.
- `decisions_without_delegation(rt) -> list` for the IC-1 test query. Mark `record_decision` with `@implements("CD-1", "IC-1", "199")`.
- Tests with `pytest.mark.spec("CD-1", "CD-2", "IC-1", "IC-2")`: an approval inside the authority; over the exposure limit; an unmet standard with and without an exception; the decider entered the income (refused), then with a compensating control (allowed); a denial with no reason; a reduced approval goes to `counter_offered`; `decisions_without_delegation` is empty.

## Do not change

- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- c03-states: `transition`, `state_for_decision`.
- c07-rule-engine: current determinations.
- a06-loader: the demonstration users.

## Done when

- A decision can not be recorded in another way than `record_decision`.
- The gate passes.

## Record

Gate: `python3 scripts/dev.py check && python3 scripts/trace.py require CD-1 CD-2 IC-1 IC-2 199 200`. Result: 979 tests passed, trace ok. Date: 2026-12-04.

Interfaces for later steps:

- `los.workflow.decision.record_decision(rt, application_id, decision, *, by, risk_rating, adverse_reasons=(), standards=(), exceptions=(), counteroffer_terms=None, counteroffer_expires_at=None, applicant_requested_lower_amount=False, approved_terms=None) -> decision_id`. The extra keyword `approved_terms` is `{credit_request_id: {field: value}}`. It adds term fields that the facts do not give (`payment_amount`). `counteroffer_terms` has the same shape. An approval writes `credit_request.approved_amount` and a `term_set` row at stage `approved`.
- `los.workflow.decision.decisions_without_delegation(rt) -> list[str]` (IDs of decisions).
- Gate G-03: `record_decision` reads `los.workflow.gates.GATES["G-03"]` at call time (a callable `(rt, application_id, **context)` that returns an object with `passed` and `blockers`; each blocker has `text`). If the module or entry does not exist, the gate step is skipped. The gate step (not yet written) must match this, or change `_gate_blockers`.
- `los.controls`: `DUTY_PAIRS`, `who_entered`, `check_duty_pair`, `record_compensating_control(rt, application_id, pair, *, reason, approved_by, first_users, second_user) -> control_id`, `has_compensating_control`. The pairs `authorize_vs_release` and `change_payee_vs_release` are for the funding step: call `check_duty_pair` there.
- `los.workflow.terms`: `record_terms`, `current_terms`, `reconcile -> list[Difference(field, value_a, value_b)]`, `STAGES`, `FIELDS`. Rows of `term_set` and `compensating_control` are append-only (triggers).
- Tables: `delegation` (loaded from `data/reference/delegations.csv`), `compensating_control`, `term_set`.
- Risk rating is 1 to 14; the code set has 1 to 5 only. See `docs/spec/issues/c08-decision-risk-rating-scale.md`.
- Limit: nothing in the database blocks a direct write of a `credit_decision` fact. `record_decision` is the one function that does it. The seed loader can still load decision rows.

## Resume notes

(none)

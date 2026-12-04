---
id: c16-services-intake
status: pending
depends_on: [c01-calc, c03-states, c04-deadlines-engine, c07-rule-engine, c09-notices-core, c11-monitoring]
touches:
  - src/los/services/__init__.py
  - src/los/services/intake.py
  - src/los/services/facts.py
  - src/los/services/pricing.py
  - src/los/services/valuation.py
  - tests/services/test_intake.py
  - tests/services/test_facts.py
  - tests/services/test_pricing.py
  - tests/services/test_valuation.py
  - docs/spec/issues/c16-services-intake-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require 001 059 049
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Write the services that take an application from first contact to underwriting

A service is one user action that joins several process modules. The screens and the acceptance tests call services; they never call the fact store or the engines directly.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II sections 3.3, 3.5 (`VALUATION`), 3.7, 6.1, 6.2.
- `plans/los-poc/architecture.md`: sections 3 (layer 7), 12 and 13.
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- Each service takes `rt` and `by=` (the acting user ID). Each one ends with `run_rules(rt, application_id)` when it changed facts; the deadline engine then runs from the event that the rule engine records.
- `src/los/services/intake.py`: `create_application(rt, *, by, channel, received_at=None) -> application_id` (a new ID from `new_id()`, so that it holds no applicant data: requirement 001; records EV-01; transition `inquiry` to `received`); `add_party(rt, application_id, party_id or new party facts, role, liability, signs_note, *, by)`; `add_credit_request(rt, application_id, facts, purposes, *, by)` (the purpose amounts must sum to the requested amount, else `FactError`); `add_collateral(rt, credit_request_id, collateral facts, link facts, *, by)`; `record_intent_to_proceed(rt, application_id, *, by, method, who)` (EV-06); `mark_incomplete(rt, application_id, missing_items, *, by)` (transition to `incomplete`; the caller sends N-02); `items_supplied(...)`; `mark_complete(rt, application_id, *, by)` (sets `completed_at`, EV-04, transition to `complete` and then `underwriting`: requirement 059); `withdraw(rt, application_id, *, by)` (EV-12, transition to `withdrawn`).
- `src/los/services/facts.py`: `record_facts(rt, entity, entity_id, values, *, by, source, as_of_date=None, verification_status="stated", supporting_document_id=None, change_reason=None) -> list[Fact]`: one transaction; a `FactError` names the field so that a form can show it; when the entity is a party or an application and a TRID element is now on file (`legal_name`, an income figure, `tax_id`, the collateral address, a value estimate, `requested_amount`), call `record_trid_element`. `application_of(rt, entity, entity_id)` finds the applications that an entity belongs to. `fact_history(rt, entity, entity_id, attribute)` for the screens.
- `src/los/services/pricing.py`: `price(rt, credit_request_id, terms, *, by)`: store the `pricing_terms` facts; record EV-09 when `rate_set_date` is set or changed; then `derive_pricing(rt, credit_request_id)`: when AR-03 is `covered`, compute `apr`, look up `apor` for the rate-set date and store `apor`, `apor_table_date`, `apor_term_used` and `rate_spread`; when AR-09 is `required`, compute and store `eir` (stock from the `stock_purchase` entity, origination charges from the `fee` rows with `origination_charge_for_eir`); each with the source `system_derived`. Derive the Bool facts `finance_charge` and `origination_charge_for_eir` of each fee with a small table in the module (a fee paid to the creditor for making the loan is both; a third-party appraisal fee is neither); write an issue that the finance charge rules are simplified. Mark with `@implements("049")`.
- `src/los/services/valuation.py`: `order_valuation(rt, collateral_id, *, by, evaluator_party_id)` (creates the `valuation` entity; the ordering user is the `collected_by` of its first fact); `complete_valuation(rt, valuation_id, facts, *, by)` (sets `completed_at`, records EV-08); `mark_relied_on(rt, valuation_id, *, by)` (exactly one valuation of a collateral is flagged; the others are set to false).
- Tests: a full path from `create_application` to `underwriting` on new data with the deadlines DL-09 and DL-08 opening and closing; the purpose sum check; the six TRID elements entered through `record_facts` give EV-03 once; pricing on a covered loan stores the spread, and on an exempt loan stores the EIR; the valuation events.

## Do not change

- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- The steps in `depends_on`. The rules of group b can be absent in your worktree: write the tests so that they pass with AR-01 and AR-03 alone, and insert determination rows where a test needs another rule.

## Done when

- No function of `los.web` or of a test under `tests/acceptance/` needs to call `rt.store.set` directly for these actions.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes).

## Resume notes

(none)

---
id: c06-deadlines-conditions
status: done
depends_on: [c04-deadlines-engine]
touches:
  - src/los/deadlines/conditions.py
  - data/reference/deadline_rules/c06-deadlines-conditions.csv
  - tests/deadlines/test_conditions.py
  - docs/spec/issues/c06-deadlines-conditions-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require DL-03 DL-17 DL-24 DL-25 DL-26 DL-27 DL-28 DL-29 DL-30 DL-33 DL-34 DL-R3
claimed_by: claude sonnet
claimed_at: "2026-12-04T18:04:03Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Add the deadlines that are conditions before an act, and the waiver rule

Some deadlines have no day count: the act must be done before closing, before commitment or before the loan is made. The engine keeps a row for each, and the gates of later steps read the rows.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 7.2 (the rows named in the gate, and DL-R3).
- `plans/los-poc/architecture.md`: section 10.
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- `data/reference/deadline_rules/c06-deadlines-conditions.csv`: one row for each deadline in the gate, `method` `condition` (or `function` for DL-27). The trigger is the event that makes the duty exist; for a duty that comes from a determination, use the trigger `determinations_changed` and the `applies_when` condition. Conditions: DL-03 `AR-04=covered`; DL-17 `AR-05.escrow_required=true`; DL-24 `AR-09=required`; DL-25 the parameter `offers_differential_rates` (the engine has no parameter condition: write DL-25 as a `function` row); DL-26 a structure is taken as collateral (function: `AR-16` outcome is not `no_structure`); DL-27 and DL-29 `AR-16.notice_required=true` and `AR-16.escrow_required=true`; DL-28 `AR-16=designated_loan`; DL-30 `AR-18=notice_required` or `AR-18=score_disclosure_exception` (two rows); DL-33 AR-12 outcome is not `in_territory` (function); DL-34 always, before commitment.
- `stops_on`: the event that proves the act. Use the notice events of architecture section 11 with the notice ID in the name, for example `notice_sent:N-04` for DL-24, `notice_sent:N-05` for DL-25, `notice_received:N-06` for DL-27, `notice_sent:N-07` for DL-29; and plain events for the others: `flood_determination_completed` (DL-26), `flood_insurance_in_force` (DL-28), `escrow_account_established` (DL-17), `settlement_provider_list_sent` (DL-03), `risk_based_pricing_notice_sent` (DL-30), `territory_requirement_met` (DL-33), `lending_limit_checked` (DL-34). Register each plain type with `register_event_type`.
- `src/los/deadlines/conditions.py`: the functions; `condition_state(rt, application_id, rule_id) -> str` gives `met`, `open` or `not_applicable` for one condition (gates call it); DL-27 also has a date: the parameter `flood_notice_lead_days` before the expected closing date, when that date is known.
- DL-R3: `record_waiting_period_waiver(rt, application_id, *, by, statement_document_id, signed_by_party_ids, emergency_description)`. It refuses (`ControlError`) when a consumer who is primarily liable did not sign, when the description is empty, or when the document is marked as a pre-printed form (`document.document_type` `preprinted_waiver_form`). A valid waiver sets the open `not_before` rows of DL-02 and DL-05 to `waived`. The system has no template for the statement and must never generate one: say this in the docstring. Mark with `@implements("DL-R3")`.
- Tests with `pytest.mark.spec(...)` for each ID: the row appears when the determination holds and not when it does not; the stop event sets it to `met`; `condition_state`; the three refusals of the waiver and one valid waiver.

## Do not change

- `src/los/deadlines/engine.py` and the files of step c04.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- c04-deadlines-engine: the engine and `earliest_consummation_date`.

## Done when

- `python3 scripts/trace.py coverage` shows no missing DL ID after this step and c05 (see the record of c05).
- The gate passes.

## Record

Gate: `python3 scripts/dev.py check && python3 scripts/trace.py require DL-03 DL-17 DL-24 DL-25 DL-26 DL-27 DL-28 DL-29 DL-30 DL-33 DL-34 DL-R3`. Result: 971 tests passed, 12 IDs have their markers. Date: 2026-12-04.

Decisions for later steps:

- `los.deadlines.conditions.condition_state(rt, application_id, rule_id) -> "met" | "open" | "not_applicable"`. It reads the rule and its stop events, not the rows. For `DL-30` it covers the rows `DL-30` and `DL-30 score`. A missing or `indeterminate` determination gives `open` (DT-1).
- `record_waiting_period_waiver(rt, application_id, *, by, statement_document_id, signed_by_party_ids, emergency_description) -> Event`. It records the event `waiting_period_waived` and sets open DL-02 and DL-05 rows to `waived`.
- `flood_notice_due_date(rt, application_id)` and `expected_closing_date(rt, application_id)`: the date is the payload key `expected_closing_date` of the latest event that has it.
- DL-25, DL-26, DL-27, DL-28, DL-29 and DL-33 are `function` rows (the engine `applies_when` reads only the application and credit requests). `DL-30 score` is the second DL-30 row.
- Stop events are registered as plain types, for example `notice_sent:N-04` and `notice_received:N-06`.
- Issue file: `docs/spec/issues/c06-deadlines-conditions-readings.md`.

## Resume notes

(none)

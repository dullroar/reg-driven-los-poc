---
id: c04-deadlines-engine
status: done
depends_on: [c02-events, a09-rules-base]
touches:
  - src/los/deadlines/__init__.py
  - src/los/deadlines/engine.py
  - src/los/deadlines/trid.py
  - src/los/db/schema/42_deadlines.sql
  - data/reference/deadline_rules/c04-deadlines-engine.csv
  - tests/deadlines/test_engine.py
  - tests/deadlines/test_trid.py
  - docs/spec/issues/c04-deadlines-engine-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require DL-01 DL-02 DL-04 DL-05 DL-06 DL-07a DL-07b DL-R2
claimed_by: claude sonnet
claimed_at: "2026-12-04T18:00:53Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Write the deadline engine and the TRID deadlines

The engine turns events into deadline rows. A deadline rule is a data row where a row can say it, and a small function where it can not. This step writes the engine and the deadlines of the TILA-RESPA disclosures.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II sections 3.10 (`DEADLINE`), 6.2, 7.1, 7.2 (DL-01 to DL-07b, DL-R2) and tests AT-01 to AT-04.
- `plans/los-poc/architecture.md`: sections 8 and 10 (the engine is specified there; follow it).
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- `src/los/db/schema/42_deadlines.sql`: `deadline` (`deadline_id`, `application_id`, `deadline_rule_id`, `trigger_event_id`, `subject_id`, `due_at` as a date or null, `status` in `open`, `met`, `missed`, `waived`, `not_applicable`, `satisfied_by_event_id`, `class` M or O, `note`, `created_at`), unique on (`application_id`, `deadline_rule_id`, `trigger_event_id`, `class`).
- `src/los/deadlines/engine.py`: `load_rules(reference_dir) -> list[DeadlineRule]` reads every CSV file of `data/reference/deadline_rules/`; the decorator `deadline(rule_id)` registers a function `(rt, application_id, rule, trigger_event) -> Computed(due_at, note) | None` for rows with `method` `function`; `applies(rt, application_id, rule) -> bool` evaluates `applies_when` against the current determinations (use `los.rules.determinations.effective_outcome`; an `indeterminate` outcome counts as applies, because it is the more restrictive reading (DT-1)); `sync(rt, application_id)` as architecture section 10 says; `deadlines_of(rt, application_id, status=None)`; `mark_missed(rt, today)` sets open rows with `due_at` before today to `missed`.
- Register `sync` with `@on_event("*")`. `sync` must not record an event itself (no loop).
- `not_before` rows give the earliest date of consummation. `earliest_consummation_date(rt, application_id) -> date | None`: the latest `due_at` of the open or met `not_before` rows of the application (DL-R2). It reads every `not_before` row, so later steps add DL-14 and DL-16 with no change here. Mark with `@implements("DL-R2")`.
- `data/reference/deadline_rules/c04-deadlines-engine.csv`: DL-01 (EV-03, 3 BD-G, stops on EV-05, applies when `AR-04=covered`), DL-02 (EV-05, not before the 7th BD-P), DL-04 (EV-07, function), DL-05 (EV-14, not before the 3rd BD-P), DL-06 (function: the event `corrected_cd_received` gives a new 3 BD-P wait), DL-07a (EV-16, 60 CD), DL-07b (function: 30 CD after the event `post_consummation_event_info`). Register the plain event types that you need with `register_event_type`.
- `src/los/deadlines/trid.py`: the functions for DL-04, DL-06 and DL-07b. DL-04 has two parts: the revised estimate is due 3 BD-G after EV-07; and consummation is not before the 4th BD-P after the consumer receives it (receipt in the payload of the event `revised_le_received`, else presumed with `presumed_receipt`). Write the two parts as two rows of the table (`DL-04` with class M and a second `not_before` row with the note `DL-04 receipt`).
- Receipt: an event payload can carry `received_at` and `receipt_basis` (`actual` or `presumed`). For EV-05 with no actual receipt, the DL-02 count runs from delivery or mailing (the rule text), not from receipt.
- Tests with `pytest.mark.spec(...)` for each DL of this step, using the dates of AT-01 to AT-04 (do not use the `AT-` marks): EV-03 on Monday 2027-03-01 gives DL-01 due 2027-03-04; an estimate mailed 2027-03-04 gives earliest consummation 2027-03-12; a closing disclosure received 2027-03-09 gives 2027-03-12; a corrected disclosure received 2027-03-11 moves it to 2027-03-15. Also: `sync` twice writes nothing new; a deadline made from an old event uses the time of that event; a row whose condition stops holding becomes `not_applicable`; EV-05 sets DL-01 to `met`; `mark_missed`.

## Do not change

- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- c02-events: `record_event`, `on_event`, `register_event_type`.
- a08-calendars: the day counts.
- a09-rules-base: the determination store.

## Done when

- Each deadline of this step is a row with its `spec_id`, and `python3 scripts/trace.py require` passes for them.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes).

## Resume notes

(none)

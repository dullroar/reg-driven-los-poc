---
id: c05-deadlines-notice-clocks
status: done
depends_on: [c04-deadlines-engine]
touches:
  - src/los/deadlines/notice_clocks.py
  - data/reference/deadline_rules/c05-deadlines-notice-clocks.csv
  - tests/deadlines/test_notice_clocks.py
  - docs/spec/issues/c05-deadlines-notice-clocks-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require DL-08 DL-09 DL-09a DL-10 DL-11 DL-12 DL-13 DL-14 DL-14a DL-14b DL-15 DL-16 DL-18 DL-19 DL-20 DL-21 DL-22 DL-23 DL-31 DL-32 DL-R1
claimed_by: claude sonnet
claimed_at: "2026-12-04T18:04:56Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Add the deadlines of notices, appraisal copies, credit review and the HMDA register

The deadlines that count days from an event: Regulation B notices, appraisal copies, the FCA decision notice and credit review, and the HMDA register. Most are data rows.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 7.2 (the rows named in the gate, and DL-R1), CAL-3, CAL-4, tests AT-05, AT-07, AT-16, AT-17, AT-19.
- `plans/los-poc/architecture.md`: section 10.
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- `data/reference/deadline_rules/c05-deadlines-notice-clocks.csv`: one row for each deadline in the gate. Use `days_after` with a number where the specification gives a number, and the name of a parameter where it gives **[P]**: DL-09a `incomplete_cure_days`, DL-12 `regime_c_notice_days` (applies when `AR-06=regime_c`), DL-18 `prompt_decision_notice_days`. DL-13, DL-14, DL-14a and DL-15 use the calendar `REG-B` (CAL-3). FCA periods use `CD` (CAL-4).
- Conditions: DL-13 and DL-14 apply when `AR-07.appraisal_copies_required=true`; DL-15 and DL-16 when `AR-05=hpml`; DL-08 does not apply under regime C (write `AR-06=regime_a` and `AR-06=regime_b` as two rows, or add an `in` form to `applies_when` in the engine: you may not change the engine in this step, so use two rows).
- `src/los/deadlines/notice_clocks.py`: functions for the rows that a day count can not say. DL-14: the copy is due promptly on completion (use the completion date) or 3 business days before consummation, the earlier; it is also a `not_before` row for consummation (3 `REG-B` business days after the copy is delivered), unless a waiver (DL-14a) is on file. DL-16: the same with no waiver. DL-14b and the second part of DL-16: 30 CD after the event `will_not_consummate`. DL-18: never later than DL-08 or DL-12: take the earlier date. DL-19: 30 CD after the applicant receives the notice (EV-11 with `received_at`); `review_request_is_timely(rt, application_id, received_on) -> bool`. DL-20: at least 15 CD before the committee meeting (the event `committee_meeting_scheduled` carries the meeting date; the due date is the meeting date minus 15 days). DL-21: 30 CD after the meeting. DL-31: 30 CD after the end of the calendar quarter of the final action. DL-32: March 1 of the next year.
- DL-R1: `warnings(rt, application_id)` adds a class O row for each open class M row that has a date: due at the M date minus the parameter `deadline_warning_lead_days` (calendar days), with the note `internal warning, not the legal deadline`. Run it from an `@on_event("*")` handler after the engine, or call it at the end of the data flow that you choose; say which in the record. Mark with `@implements("DL-R1")`.
- Tests with `pytest.mark.spec(...)` for each ID: AT-05 values (complete 2027-03-01 gives DL-08 due 2027-03-31 and a class O warning row before it); AT-16 values (received 2027-04-05: a request on 2027-05-05 is timely, on 2027-05-06 it is not); AT-17 values (meeting 2027-06-01: notice due by 2027-05-17, decision due by 2027-07-01); AT-19 values (final action 2027-02-10: register row due 2027-04-30); DL-13 on the third business day with both calendars giving the same date and with a Saturday making them differ. Do not use the `AT-` marks.

## Do not change

- `src/los/deadlines/engine.py` and the files of step c04.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- c04-deadlines-engine: the engine, the `deadline` decorator, `sync`, `earliest_consummation_date`.

## Done when

- `python3 scripts/trace.py coverage` shows no missing ID among those in the gate.
- The gate passes.

## Record

Gate: `python3 scripts/dev.py check && python3 scripts/trace.py require DL-08 ... DL-R1` (the IDs of the gate). Result: 980 tests passed; `trace.py require` said "ok: 21 ID(s) have their markers". Date: 2026-12-04.

Decisions for later steps:

- `los.deadlines.notice_clocks` registers its functions, event types and the waiver handler on import. The engine does not import it. The start-up code (or the first step that needs these rows) must import it.
- DL-R1 runs by `warnings(rt, application_id)`. It does not run on import, because an `@on_event("*")` handler would add class O rows to the c04 tests. `install_warning_handler()` registers the handler (after the engine handler); call it once at start-up. A `not_before` row gets no warning. An O row becomes `not_applicable` when its M row is not open.
- `review_request_is_timely(rt, application_id, received_on: date) -> bool` uses the last EV-11 event (`received_at` in its payload, else the event day).
- New event types (all plain, registered with `register_event_type`): see the issue file `docs/spec/issues/c05-deadlines-notice-clocks-event-names-and-readings.md`. `committee_meeting_scheduled` carries `meeting_date` in its payload.
- Rule rows with a suffix in `spec_id`: `DL-08 regime b`, `DL-14 waiting`, `DL-16 waiting`, `DL-16 not closed`. The engine keys a row by `spec_id`, so two rows with one `spec_id` and different `applies_when` would flip each other. DL-14 waiting and DL-16 waiting are `not_before` rows, so `earliest_consummation_date` includes them.
- A waiver event (`appraisal_copy_waiver`) sets the open `DL-14 waiting` rows to `waived`.
- DL-15 has a function that gives no row until AR-05 has a determination. The c04 tests would fail otherwise (the engine reads a missing determination as "applies").
- DL-18 reads the DL-08 and DL-12 rows of the application (open or met) and takes the earlier date.
- DL-31 uses EV-10 as the final action. DL-32 uses the event `reporting_year_ended`.

## Resume notes

(none)

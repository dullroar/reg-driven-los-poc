---
id: c14-reports
status: done
depends_on: [c11-monitoring, c12-gates-decision, c05-deadlines-notice-clocks]
touches:
  - src/los/reports/*
  - src/los/workflow/gates/g08.py
  - src/los/db/schema/49_reports.sql
  - tests/reports/*
  - docs/spec/issues/c14-reports-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require G-08 IC-4 IC-5 IC-6 080 104 105
claimed_by: ""
claimed_at: ""
evidence: "gate passed 2026-12-04: dev.py check (1324 passed) and trace.py require (7 IDs ok)"
---

# Write the HMDA register, the YBS report, the lineage query, the interface batch control and the board report

Regulatory reports are the end of the fact pattern: each value on a report must trace back through a determination to fact versions and their source documents.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part I section E (HMDA, requirements 105 to 120) and section D (YBS, 095 to 104); Part II sections 7.3 (G-08), 10 (IC-4, IC-5, IC-6), rules AR-08 and AR-14, test AT-19.
- `plans/los-poc/architecture.md`: sections 4 and 11.
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- `src/los/db/schema/49_reports.sql`: `hmda_register_row` (`application_id`, `credit_request_id`, `quarter`, `row` as JSON, `validated`, `problems` as JSON, `built_at`), `hmda_exclusion` (`credit_request_id`, `reason`, `documented_by`), `hmda_quarter_lock` (`quarter`, `locked_at`, `locked_by`), `interface_batch` (`batch_id`, `name`, `record_count`, `control_total`, `status` built, sent, accepted or held, `built_at`).
- `src/los/reports/hmda.py`: `uli(lei, loan_id) -> str`: the LEI, the loan ID in capital letters and digits, and the two check digits of the ISO 7064 MOD 97-10 method (requirement 105; test it with the worked example in Regulation C Appendix C if you know it for certain, else with a round trip of your own `check_uli`). `build_row(rt, credit_request_id, *, by, user_roles) -> dict` for a credit request with AR-08 `reportable` and a final action: ULI, application date, action taken (the external code of the code set), action date, loan amount, loan purpose (from the AR-08 details), the business purpose flag, occupancy, lien status, the census tract, the rate spread when the loan is an HPML, income in thousands, and the monitoring information through `los.monitoring.read` (this needs the compliance role). The numeric codes of the Filing Instructions Guide are **[U]**: keep the internal codes in the row, and write an issue that names the fields that still need the official mapping.
- `validate_row(row) -> list[str]` (each required field is present). `build_quarter(rt, quarter, *, by, user_roles)`. Mark with `@implements("080")`.
- `src/los/workflow/gates/g08.py`: G-08 (`context`: `quarter`): each application with a final action in the quarter and a `reportable` credit request has a validated row or a row in `hmda_exclusion`. `lock_quarter(rt, quarter, *, by)` refuses when the gate fails.
- `src/los/reports/ybs.py`: `ybs_report(rt, period_start, period_end) -> dict`: counts and amounts of booked loans by the three flags, read from the origination snapshots (never recomputed: requirement 103). Mark with `@implements("104")`.
- `src/los/reports/lineage.py`: `lineage(rt, determination_id) -> Lineage`: the determination, the fact versions that it read (value, source, collected by, supporting document), the parameter versions, and the earlier determinations that it read, to any depth. `lineage_of_report_value(rt, report, key, field)` resolves a register field or a YBS flag to its determination or its fact. Mark with `@implements("IC-4")`.
- `src/los/reports/interfaces.py`: `build_batch(rt, name, records, amount_field) -> Batch` writes the count and the control total; `receive_batch(rt, batch_id, records)` compares the count and the total and sets `held` on a mismatch. The example interface is the export of booked loans to a core system as CSV text. Mark with `@implements("IC-5")`.
- `src/los/reports/board.py`: `overrides_and_exceptions(rt, period_start, period_end) -> list`: the determination overrides, the decision exceptions and the compensating controls of the period, from the records. Mark with `@implements("IC-6")`.
- Tests with `pytest.mark.spec(...)`: the ULI check digits; a row for a seeded reportable loan; a missing field blocks the lock (G-08) and a documented exclusion lets it pass; the YBS report equals the snapshots after a fact changes; lineage of a rate-spread value reaches a fact with a source; a batch with one record dropped is held; the board report lists an override that the test creates.

## Do not change

- `src/los/workflow/gates/__init__.py`.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- c11-monitoring: `read`, `should_request`.
- c12-gates-decision: the gate frame.
- c13 may not be merged: build booked loans directly in the database in your tests.

## Done when

- An underwriter role can not build a register row with monitoring information (the monitoring store refuses and logs).
- The gate passes.

## Record

Gate: `python3 scripts/dev.py check && python3 scripts/trace.py require G-08 IC-4 IC-5 IC-6 080 104 105`. Result: 1324 tests passed; the trace check printed `ok: 7 ID(s) have their markers`. Date: 2026-12-04.

Decisions for later steps:

- `los.reports.hmda`: `uli(lei, loan_id)`, `check_uli(value)`, `loan_id_for(credit_request_id)`, `quarter_bounds("2027Q1")`, `is_locked`, `final_actions(rt, quarter)`, `build_row(rt, credit_request_id, *, by, user_roles)` (raises `RestrictedError` without the role `compliance`), `validate_row(row) -> list[str]`, `build_quarter(rt, quarter, *, by, user_roles)` (stores `hmda_register_row`), `document_exclusion(rt, credit_request_id, reason, *, by)`.
- `los.workflow.gates.g08`: gate `G-08` with `check(rt, "G-08", "", quarter="2027Q1")` (the application ID is not used) and `lock_quarter(rt, quarter, *, by)`. `gates/__init__.py` is unchanged, so the gate registers when `g08` is imported; `los.runtime.discover` does that.
- `los.reports.ybs.ybs_report(rt, start, end)`: reads `origination_snapshot.content`. Shape in `docs/spec/issues/c14-reports-snapshot-shape.md`. c13 must write `determinations` (a list with the AR-14 entry and its `details`) and `term_sets.booked.amount`.
- `49_reports.sql` also holds `CREATE TABLE IF NOT EXISTS origination_snapshot` with the columns of c13. It is a no-op after `48_closing.sql`.
- `los.reports.lineage`: `lineage(rt, determination_id) -> Lineage` (`.determination`, `.facts`, `.parameters`, `.earlier`, `.all_facts()`), `lineage_of_report_value(rt, "hmda"|"ybs", key, field) -> ValueLineage`.
- `los.reports.interfaces`: `build_batch`, `mark_sent`, `receive_batch(rt, batch_id, records, amount_field="amount")`, `export_booked_loans(rt) -> (Batch, csv_text)`, `to_csv`, `from_csv`.
- `los.reports.board.overrides_and_exceptions(rt, start, end)`: items with `kind`, `date`, `subject`, `details`, oldest first.
- Issues: `c14-reports-hmda-codes.md` (FIG codes **[U]**), `c14-reports-snapshot-shape.md`.

## Resume notes

(none)

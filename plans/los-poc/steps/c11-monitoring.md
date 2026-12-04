---
id: c11-monitoring
status: done
depends_on: [a10-runtime, a09-rules-base]
touches:
  - src/los/monitoring.py
  - src/los/db/schema/47_access_log.sql
  - tests/test_monitoring.py
  - docs/spec/issues/c11-monitoring-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require MI-1 MI-2 127
claimed_by: claude sonnet
claimed_at: "2026-12-04T18:07:29Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Write the restricted store for monitoring information

Ethnicity, race, sex, marital status and age are collected for the government and must never reach a credit decision. This step is the only door to that data.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 3.8 (all, MI-1, MI-2), rules AR-07 and AR-08, test AT-22.
- `plans/los-poc/architecture.md`: sections 7 and 12.
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- `src/los/db/schema/47_access_log.sql`: `access_log` (`log_id`, `at`, `user_id`, `roles`, `action` read or write, `entity`, `application_id`, `party_id`, `allowed` 0 or 1, `reason`); triggers refuse UPDATE and DELETE.
- `src/los/monitoring.py`: `should_request(rt, application_id) -> Request(requested, basis)`: true when a current AR-07 determination has `monitoring_information_required` true or a current AR-08 determination has `collect_demographics` true; `basis` names the rule (and for HMDA says that the disaggregated categories apply). An `indeterminate` AR-07 or AR-08 gives `requested=False` with the basis `not yet decided`. No staff choice is an input. Mark with `@implements("MI-1")`.
- `record(rt, application_id, party_id, values, *, by, user_roles)`: refuse with `ControlError` when `should_request` is false; write through `rt.store` with `restricted_ok=True`; log the write. Derive `age` from the date of birth at the application date (`received_at`).
- `read(rt, application_id, party_id, *, by, user_roles) -> dict`: allowed only for the role `compliance`. Every call writes an `access_log` row, allowed or not. A refused call raises `RestrictedError` after the log row is committed. Mark with `@implements("MI-2", "127")`.
- `access_log_of(rt, application_id)` for the compliance screen.
- Tests with `pytest.mark.spec("MI-1", "MI-2")`: the AT-22 case in small: an underwriter's read is refused and logged; a compliance read is allowed and logged; `rt.store.get("monitoring_information", ...)` without the keyword is refused; no view `monitoring_information_current` exists; `should_request` follows the two determinations; a write when no rule requests the data is refused. Also a static test: no module under `src/los/rules/`, `src/los/workflow/` or `src/los/calc/` contains the text `monitoring_information` or imports `los.monitoring`. Do not use the `AT-22` mark.

## Do not change

- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- a05-facts: the `restricted_ok` keyword.
- a09-rules-base: current determinations.

## Done when

- The static test is in place and passes.
- The gate passes.

## Record

Gate: `python3 scripts/dev.py check && python3 scripts/trace.py require MI-1 MI-2 127`. Result: 1077 tests passed; 3 IDs have markers. Date: 2026-12-04.

Interface of `los.monitoring`:

- `should_request(rt, application_id) -> Request(requested, basis)`. Any credit request with AR-07 or AR-08 true gives `requested`. No determination or `indeterminate` gives `basis == "not yet decided"`.
- `record(rt, application_id, party_id, values, *, by, user_roles) -> dict`: `ControlError` when not requested (logged as a refused write). Derives `age` when `date_of_birth` and `received_at` facts exist.
- `read(rt, application_id, party_id, *, by, user_roles) -> dict`: only the role `compliance`; else `RestrictedError` after the log row is committed.
- `access_log_of(rt, application_id) -> list[AccessLogRow]`.
- Table `access_log` (`src/los/db/schema/47_access_log.sql`); triggers refuse UPDATE and DELETE.
- The static test matches the whole word `monitoring_information`, because AR-07 has the detail key `monitoring_information_required`.

## Resume notes

(none)

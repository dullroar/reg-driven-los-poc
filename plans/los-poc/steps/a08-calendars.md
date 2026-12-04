---
id: a08-calendars
status: done
depends_on: [a02-foundation, a03-institution]
touches:
  - src/los/calendars.py
  - tests/test_calendars.py
  - docs/spec/issues/a08-calendars-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require CAL-1 CAL-2 CAL-3 CAL-4
claimed_by: claude sonnet
claimed_at: "2026-12-04T17:43:43Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Write the three calendars and the day counting rules

Three ways to count days: calendar days, general business days and precise business days (specification section 7.1). Every deadline names one.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II sections 7.1 and 11 (tests AT-01 to AT-05 give worked dates).
- `plans/los-poc/architecture.md`: section 10.

## Change

- `src/los/calendars.py`: class `Calendars(holidays, office_closed)` and `Calendars.from_reference(reference_dir)`.
- `is_business_day(day, calendar)` for `CD`, `BD-G` and `BD-P`. `BD-G`: not Saturday, not Sunday, not a holiday, not in `office_closed` (the demonstration office opens Monday to Friday). `BD-P`: every day except Sundays and the legal holidays themselves (the column `date` of `holidays.csv`); Saturdays count. `BD-G` uses the column `observed_date`, because that is the day on which the office is closed. When July 4 is a Saturday and is observed on Friday July 3, that Friday is a precise business day (Regulation Z comment 2(a)(6)-2) and is not a general business day. Write an issue of kind `improvement` that proposes this sentence for specification section 7.1.
- `add_days(start, count, calendar) -> date`: counting starts the day after `start` (CAL-1). `nth_day_before(end, count, calendar)` for periods that count back from consummation.
- `presumed_receipt(sent) -> date`: 3 precise business days after delivery or mailing (CAL-2).
- `stricter(first, second, direction)`: CAL-3. For a period that must end by a date, the stricter result is the earlier date; for a waiting period, the later date. `reg_b_business_days(start, count, direction)` computes with `BD-G` and with `BD-P` and returns the stricter. It reads no parameter: decision OI-04 can later replace it.
- `FCA_PART_617_CALENDAR = "CD"` with a comment that names CAL-4.
- Mark each function with `@implements(...)` for its `CAL-` ID.
- Tests with `pytest.mark.spec`: the dates of AT-01 to AT-04 as plain date arithmetic (do not use the `AT-` marks here; the acceptance steps own them); a holiday in the window; a Saturday in a `BD-P` count; year end; Christmas Day 2027 (a Saturday, observed on Friday 2027-12-24): the Friday is a `BD-P` day and not a `BD-G` day, the Saturday is neither.

## Do not change

- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- a03-institution: `holidays.csv` and `office_closed.csv`.

## Done when

- The module reads no clock and no database.
- The gate passes.

## Record

Gate `python3 scripts/dev.py check && python3 scripts/trace.py require CAL-1 CAL-2 CAL-3 CAL-4` passed on 2026-12-04 (181 tests).

Signatures in `src/los/calendars.py` (every function takes the `Calendars` object as its last argument):

- `Calendars(holidays: dict[date, date], office_closed: frozenset[date])`; `Calendars.from_reference(dir)`.
- `is_business_day(day, calendar, calendars)`; calendar names `CD`, `BD-G`, `BD-P` (constants `CD`, `BD_G`, `BD_P`).
- `add_days(start, count, calendar, calendars)`, `nth_day_before(end, count, calendar, calendars)`.
- `presumed_receipt(sent, calendars)`.
- `stricter(first, second, direction)` with `DEADLINE` ("deadline") or `WAITING` ("waiting").
- `reg_b_business_days(start, count, direction, calendars)`.
- `FCA_PART_617_CALENDAR`, `fca_part_617_calendar()` (carries the CAL-4 marker).
- Issue file: `docs/spec/issues/a08-calendars-observed-holiday-definition.md`.

## Resume notes

(none)

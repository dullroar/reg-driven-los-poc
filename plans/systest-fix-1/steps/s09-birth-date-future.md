---
id: s09-birth-date-future
status: done
depends_on: []
touches:
  - src/los/services/facts.py
  - tests/services/test_facts.py
lane: facts
gate: python3 scripts/dev.py test tests/services/test_facts.py tests/api && python3 scripts/dev.py check
agent: claude
fallback: codex
claimed_by: claude sonnet
claimed_at: "2026-12-07T16:43:40Z"
evidence: gate passed 2026-12-07 (driver-verified)
---
# Refuse a date of birth in the future

## The finding (SYS-D09, low)

Case EC-09: `applications.add_party` accepts a person with `date_of_birth` 2031-01-01. An impossible date (2027-02-30) is correctly refused with 422 `invalid_fact`.

## Read first

- Specification section 3.1 (party) and section 0.4 (the fact pattern).
- `src/los/services/facts.py` (where facts are checked before the store writes them).

## Change

- Write tests first: (1) a `date_of_birth` after the date of the clock is refused with 422 `invalid_fact` and the field name; (2) a `date_of_birth` equal to today is accepted (a guardian may apply for a newborn's trust); (3) the refusal writes no fact; (4) the same for `facts.record` and `applications.add_party`.
- Check it where the service validates the values of a fact. Use the demonstration clock, never the system date.

## Do not change

- The specification. Files outside `touches`. The `gate` command.

## Done when

- The input of case EC-09 is refused.
- The gate passes.

## Record

Date: 2026-12-07. SYS-D09 is repaired.

- Gate: `python3 scripts/dev.py test tests/services/test_facts.py tests/api && python3 scripts/dev.py check`. Result: pass (218 tests, then lint and 1893 tests), after `python3 scripts/dev.py fmt`.
- Before the repair, the new operation test and the new service test with 2031-01-01 failed.
- The system test (`test-cases/run.py`) did not run in this step. Step `v01-system-retest` runs it.

Decisions:

- `record_facts` (`src/los/services/facts.py`) refuses a `party.date_of_birth` after `rt.clock.today()`. This is the date of the demonstration clock in the institution time zone. Today is accepted. `Unknown` is accepted.
- The error is a `FactError` with the field `party.date_of_birth`. The transaction removes all values of the call. `applications.add_party` then writes no party and no link.
- The check is in the service, not in the fact store. A direct call of `rt.store.set` (for example, by the seed loader) does not do this check. `facts.record` and `applications.add_party` both use the service.
- The tests of the two operations are in `tests/services/test_facts.py` and use `call_operation`, because `tests/api/` is not in `touches`.

## Resume notes

(none)

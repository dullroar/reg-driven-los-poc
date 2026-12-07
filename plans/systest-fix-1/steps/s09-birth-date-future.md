---
id: s09-birth-date-future
status: pending
depends_on: []
touches:
  - src/los/services/facts.py
  - tests/services/test_facts.py
lane: facts
gate: python3 scripts/dev.py test tests/services/test_facts.py tests/api && python3 scripts/dev.py check
agent: claude
fallback: codex
claimed_by: ""
claimed_at: ""
evidence: ""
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

(none yet)

## Resume notes

(none)

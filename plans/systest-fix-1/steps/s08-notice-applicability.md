---
id: s08-notice-applicability
status: pending
depends_on: [s07-notice-incompleteness]
touches:
  - src/los/operations/notices.py
  - src/los/notices/send.py
  - tests/api/test_notices_fees.py
  - tests/notices/test_send.py
lane: notices
gate: python3 scripts/dev.py test tests/api/test_notices_fees.py tests/notices && python3 scripts/dev.py check
agent: claude
fallback: codex
claimed_by: ""
claimed_at: ""
evidence: ""
---
# Refuse to send a notice that does not apply, such as a Loan Estimate for an exempt loan

## The finding (SYS-D08, low)

Case HP-02: AR-03 and AR-04 find an agricultural loan to an LLC exempt from Regulation Z and TRID. AT-06 says that no Loan Estimate tasks exist. `notices.send` for N-08-LE still returns 200 and stores a Loan Estimate.

## Read first

- Specification section 8 (each notice and its condition) and AT-06.
- `src/los/operations/notices.py` (`notices.applicable` and `notices.send`), `src/los/notices/send.py`.

## Change

- Write tests first: (1) N-08-LE and N-08-CD are refused with 409 `workflow` (or `gate_blocked` with a blocker that names AR-04) when AR-04 is not `covered`; (2) they still go out when AR-04 is `covered`; (3) N-04 is refused when AR-09 is `not_required`; (4) a notice that the specification sends in every case (for example N-01 after a decision) is not affected.
- Use the same test of applicability that `notices.applicable` uses, so that the list and the send agree. When a determination is `indeterminate`, allow the send (a notice that is not required does no harm; a notice that is not sent can).

## Do not change

- The specification. Files outside `touches`. The `gate` command.

## Done when

- A Loan Estimate can not be sent for the loan of case HP-02.
- The gate passes.

## Record

(none yet)

## Resume notes

(none)

---
id: s08-notice-applicability
status: done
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
claimed_by: claude sonnet
claimed_at: "2026-12-07T16:52:35Z"
evidence: gate passed 2026-12-07 (driver-verified)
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

2026-12-07. The gate passed: `python3 scripts/dev.py test tests/api/test_notices_fees.py tests/notices` with 84 tests, and `python3 scripts/dev.py check` with 1913 tests. `python3 scripts/check_context.py` and `python3 scripts/check_api_parity.py --docs` passed too.

Done:

- `notices.send` answers 409 `workflow` for N-08-LE and N-08-CD when AR-04 is `not_covered`, and for N-04 when AR-09 is `not_required`. Nothing is stored.
- The function `check_applies` in `src/los/notices/send.py` does the test. It uses the `applies_when` of DL-01 (N-08-LE), DL-05 (N-08-CD) and DL-24 (N-04). `send_notice` calls it, so each way to send has the control. The operation also calls it before it builds the notice data, because an exempt loan often has no such data.
- `notices.applicable` calls the same function. A deadline row can stay open after an override until the engine runs again. The list now leaves out such a notice.
- A missing or `indeterminate` determination does not stop the send.

Decisions and limits that later steps need:

- The test is for the whole application. If one credit request is `covered`, the send goes out, also when the notice data is of another credit request.
- `notices.preview` is not changed. It stores nothing.
- Other notices have no new test. N-07 and N-10 had their own tests before this step.
- `docs/traceability.md` was not updated. Steps `s10` and `v01` do that.
- The system test (`test-cases/`) did not run in this step. Step `v01-system-retest` runs it.

## Resume notes

(none)

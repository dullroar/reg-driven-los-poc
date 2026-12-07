---
id: s10-docs-and-questions
status: pending
depends_on: [s06-party-relationship-operation]
touches:
  - docs/demo-script.md
  - data/seed/s03-farm-real-estate/README.md
  - docs/api.md
  - docs/traceability.md
  - docs/spec/issues/systest-o1-hpml-status-hidden.md
  - docs/spec/issues/systest-o2-joint-intent-timing.md
  - docs/spec/issues/systest-o3-hmda-lock-pending-application.md
  - docs/spec/issues/systest-o4-consumer-repayment-source.md
lane: docs
gate: python3 scripts/check_issues.py --closed && python3 scripts/check_api_parity.py --docs && python3 scripts/check_docs.py reader && python3 scripts/check_context.py
agent: claude
fallback: codex
claimed_by: ""
claimed_at: ""
evidence: ""
---
# Correct the two documents and record the four questions for the owner

## The finding (SYS-D10, low) and the observations O1 to O4

Documents:

- `docs/demo-script.md`, stop 7, says to send N-01 "with the method mail". The code is `us_mail` (the methods are `in_person`, `us_mail`, `courier`, `electronic`, `oral`).
- `data/seed/s03-farm-real-estate/README.md` says that a transaction value of 250000.01 gives `appraisal_licensed_or_certified`. The repayment source of s03 is farm income, not the sale or rent of real estate, so the business-loan exemption of 12 CFR 614.4260(c) applies up to 1,000,000 and AR-13 correctly gives `valuation` (AT-14; case EC-05 proves both readings).
- `docs/api.md` does not say that `facts.record` refuses a change of a fact that has a value unless `change_reason` is given (422 `invalid_fact`).

Questions for the owner (from `test-cases/results/2026-12-07-summary.md`, section "Observations"):

- O1: AR-05 gives `indeterminate` at APR 8.050 although the rate spread already makes the loan an HPML, because the seller and contract facts of the second-appraisal test are missing.
- O2: G-05 (closing) checks the evidence of joint intent. Regulation B (12 CFR 1002.7(d)(1)) needs it at application, so G-03 may be the better place.
- O3: the lock of the HMDA register of a quarter is refused because a pending application with no final action has no AR-08 determination.
- O4: AR-13 asks a consumer loan for its repayment source, to test an exemption that can not apply to a consumer loan.

## Change

- `docs/traceability.md` is generated. The earlier steps of this plan added code and tests that name specification IDs, so it is stale and `check_docs.py reader` fails. Run `python3 scripts/trace.py matrix`: it prints the table. Replace the table in `docs/traceability.md` with that output and keep the text above the table. Do not edit table rows by hand.
- Correct the three documents. Write in Simplified Technical English. Do not change the operations table of `docs/api.md` by hand.
- Write one issue file for each question, in the form of `plans/los-poc/architecture.md` section 15: kind `unclear` (O1, O3, O4) or `gap` (O2), status `deferred`. In "What this step did" write that the code is not changed. In `## Resolution` write that the owner must decide, and name the system test case that shows it (O1 EC-02, O2 HP-01, O3 HP-05, O4 HP-01).

## Do not change

- Code. The specification. Files outside `touches`. The `gate` command.

## Done when

- The documents are correct, and each question is an issue file.
- The gate passes.

## Record

(none yet)

## Resume notes

(none)

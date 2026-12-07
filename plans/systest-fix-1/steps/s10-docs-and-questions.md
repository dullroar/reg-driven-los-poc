---
id: s10-docs-and-questions
status: done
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
evidence: "2026-12-07: Full gate passed. Issues: 72 files, 0 problems. API parity: 104 operations, 104 with API tests, 0 problems. Reader and context checks passed."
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

2026-12-07: Complete. Reviewed the existing document fixes and the four deferred issue files. Commit `4207d6c` contains the traceability table update that cleared the earlier blocker.

Ran the full gate:

```text
python3 scripts/check_issues.py --closed && python3 scripts/check_api_parity.py --docs && python3 scripts/check_docs.py reader && python3 scripts/check_context.py
```

Result: exit 0. The issue check found 72 files and 0 problems. API parity found 104 operations, all with API tests, and 0 problems. The reader check found 0 problems. All context checks passed.

The documents now use `us_mail`, explain both AR-13 readings for the seed loan, and state when `facts.record` needs `change_reason`. The four questions remain deferred for the owner. No product code or specification text changed. Observation O3 has a seed-data conflict; its issue file records the evidence. Step `v01-system-retest` must run the system cases again.

## Resume notes

2026-12-07: No work remains for this step. The Record above replaces the earlier blocked status. The notes below preserve the earlier attempts.

2026-12-07 (operator): the plan now allows `docs/traceability.md` in `touches` (plan commit fec67ad). The operator merged `plan/systest-fix-1` into this branch and replaced the table with the output of `python3 scripts/trace.py matrix`. The full gate passes. Run the gate once more, then write the Record and set the status.

2026-12-07 (retry): Reviewed commit `aa2328c` on this step's branch. The worktree was clean. The three document corrections and the four deferred issues are present. Ran the exact gate again. The issue check and API parity check passed. The reader check failed with the same 15-line difference in `docs/traceability.md`. Ran `python3 scripts/check_context.py` separately; it passed. The blocker remains. No gate, scope, product code or document outside this step's scope was changed. The operator must update the traceability table outside this step before the gate can pass.

2026-12-07: blocked on one check of the gate. The work of this step is complete and committed.

Done:

- The three documents are corrected.
- The four issue files `docs/spec/issues/systest-o1-*.md` to `systest-o4-*.md` are written, with the status `deferred`.

Gate results:

- `python3 scripts/check_issues.py --closed`: pass (72 files, 0 problems).
- `python3 scripts/check_api_parity.py --docs`: pass.
- `python3 scripts/check_docs.py reader`: **fail**. `docs/traceability.md: 15 line(s) differ from python3 scripts/trace.py matrix`.
- `python3 scripts/check_context.py`: pass.

Cause: `docs/traceability.md` is stale. It was last changed before the fix steps of this plan. For example, row 006 of the matrix now names `src/los/services/relationships.py` and its tests (step `s06`), but the document does not. This step changes no code, test or reference CSV. The file `docs/traceability.md` is not in `touches`, so this step did not change it.

Necessary decision (operator): generate the table of `docs/traceability.md` again from `python3 scripts/trace.py matrix`, in a change outside this step, or add `docs/traceability.md` to `touches` of this step. Then run the gate again.

Note for the owner: observation O3 does not agree in full with the seed data. `s09-app-1` has the facts `action_taken` = `denied` and `action_taken_date` = 2027-02-10. The issue file `systest-o3-hmda-lock-pending-application.md` records this.

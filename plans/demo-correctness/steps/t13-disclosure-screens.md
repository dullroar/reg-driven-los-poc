---
id: t13-disclosure-screens
status: pending
depends_on: [t12-atr-qm]
touches:
  - src/los
  - data/reference
  - data/seed
  - data/demo
  - tests
  - test-cases
  - docs/spec/issues
  - docs/spec/deferred.csv
  - docs/api.md
  - docs/openapi.json
  - docs/data-dictionary.md
  - docs/glossary.md
  - docs/job-aids
lane: none
gate: python3 scripts/dev.py test tests/web -k 'disclosure or tolerance or cash_to_close or ability' && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Show the disclosures, the tolerances and the ability-to-repay result to the roles that use them

## Read first

- `plans/archive/role-pilot/reference/screen-standard.md`. `plans/archive/role-pilot/reference/role-matrix.md`.
- The records of steps `t03` to `t12`: the operations that they added.
- The job aids of the Loan Officer, the Customer Service Representative, the Credit Analyst and the closing roles in `docs/job-aids/`.

## Change

- Write the tests first. Give each new test a name that the `-k` expression of the gate selects. A gate that selects no test fails.
- The Loan Officer and the Customer Service Representative can preview and send the Loan Estimate and see each content item. The closing roles can do the same for the Closing Disclosure and see the cash-to-close comparison.
- The closing page shows the tolerance result and the refund duty.
- Each page says at the point of use that the document has the content and not the official layout.
- A screen calls operations only. Add a missing operation first, with its API test and its roles file.
- Add the tasks to the job aids and the walk files. Step `t14-checkpoint` makes the images.

## Done when

- A keyboard user at a width of 1280 can go from a Loan Estimate to its tolerance result and to the Closing Disclosure of the same loan.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

## Resume notes

- On December 12, 2026, the focused notice suite passed nine tests. The saved screen changes retain the selected Loan Estimate request through preview and send and show the content in the preview.
- The closing-role operation, request-scoped Closing Disclosure and cash-to-close comparison, tolerance result and refund duty, and job-aid walks still need work. The driver run stopped before independent verification because the step was incomplete. Run the gate above after the remaining work and the keyboard check at width 1280.
- The request-specific disclosure page now calls the preview and tolerance operations. A separate Closer operation sends a Closing Disclosure. It refuses a summary without settlement and comparison evidence. General notice send roles did not change.
- The Loan Estimate, tolerance and Closing Disclosure links retained the same request in a 1280-pixel keyboard check. The Loan Estimate preview in the tour was an error page, not complete content. A complete-content keyboard check is still needed.
- Failing command: `PYTHONPATH=. python3 scripts/dev.py run -- python /tmp/t13_walk_check.py` (exit 1, Customer Service Representative send: one mailing address is required).
- Working revision: `0ee9cd9`.
- Observed phase: implementation.
- Saved work: the commit that contains these notes and the disclosure screen changes.
- Missing permission or path: none.
- Next verification: add complete, sourced fictional Loan Estimate evidence to the deadline-near tour scenario, then run the Customer Service Representative and Loan Officer walks.
- The Credit Analyst walk also stops at the existing AR-22 gate for the scored home request. It needs documented ability-to-repay evidence. The closing-role walk passed. The browser harness kept tracked images unchanged.
- The full driver gate is not run in this worker. The orchestrator runs the unchanged gate after the work is complete.

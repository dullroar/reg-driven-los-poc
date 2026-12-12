---
id: t13-disclosure-screens
status: done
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
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-12T09:31:37Z"
evidence: gate passed 2026-12-12 (driver-verified)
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

- On December 12, 2026, the disclosure page and dedicated Closer operation were completed. The operation refuses a summary without settlement and comparison evidence. General notice send roles did not change. Sent disclosures are listed only for their own credit request.
- The deadline-near application has a fictional mailing address, a cent-rounded 360-payment schedule, dated APR evidence and documented Loan Estimate facts. The estimate is unsent at startup. The Customer Service Representative and Loan Officer each sent it in separate test databases and browser walks.
- Two home applications have documented ability-to-repay reviews and versioned debt-to-income calculations. The second lets the Credit Analyst walk reach the unchanged separation-of-duties check. The debt-to-income payment of the scored request is 871.11 USD; the reviewed proposed payment is 871.05 USD.
- `python3 scripts/dev.py test tests/demo/test_portfolio.py tests/demo/test_compliance_marks.py tests/web/test_t13_disclosure_screens.py tests/api/test_t13_disclosure_screens.py` passed 57 tests. The tests cover the two reviews and the two independent sends.
- `PYTHONPATH=. python3 scripts/dev.py run -- python tests/browser/disclosure_walk_check.py` passed the Customer Service Representative, Loan Officer, closing-role and Credit Analyst walks. It did not change the tracked images.
- `PYTHONPATH=. python3 scripts/dev.py run -- python tests/browser/disclosure_keyboard_check.py` passed at width 1280. An Examiner used the keyboard from the complete sent Loan Estimate through tolerance to the complete sent Closing Disclosure of the same booked credit request.
- Lint, API parity, API document generation check, data dictionary check, job-aid walk reference check and term check passed.
- On December 12, 2026, the driver ran the gate above on `0e3e078`. The five selected web tests, all 4,933 tests and 23 subtests, and all 56 HTTP cases passed. The HTTP test made 2,662 calls. The catalog, parameters, rule reads, issues, API parity, generated documents, scope and secret checks passed. The driver merged the step at `f187bac`.

## Resume notes

(none)

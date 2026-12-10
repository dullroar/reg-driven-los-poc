---
id: a14-duty-recurrence
status: pending
depends_on: [a13-shared-costs]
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
lane: none
gate: python3 scripts/dev.py test tests/deadlines tests/api -k 'recur or new_duty' && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Open a new duty when a change makes one

## Read first

- `plans/demo-correctness/reference/owner-decisions.md`, row D-10. `docs/spec/issues/s01-spec-revision-3-code-followups.md`, item 1.
- Specification section 7.2, the text on a duty that opens again, as step `a02-spec-followups` wrote it.
- `docs/spec/issues/b02-deadline-rows-once.md`; the record of step `s06-score-duty`.

## Change

- Write the tests first. Give each new test a name that the `-k` expression of the gate selects. A gate that selects no test fails.
- When a change makes a new duty (for example a new structure as collateral makes a new DL-26), open a new row. Keep the old row and its evidence.
- An act meets only the duty that it names. An earlier act never meets a new row.
- A repeated evaluation with no change opens no row (the evaluation is idempotent).
- Use the duty keys of step `s06-score-duty` where they fit. Update the issue file.

## Done when

- A second structure added after the first flood determination gives a second open DL-26 row.
- Ten evaluations with no change give the same rows as one.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

## Resume notes

- Seven focused tests failed before implementation. The tests exposed a missing new building duty, one duty for two requests, missing scoped completion, and previous notice and insurance proof that cleared unrelated current conditions. Three controls passed, including repeated score evaluations without new duties.
- DL-26 uses the request and physical building. Completion needs the current duty, matching form and supporting document. The product records the link and the actor. It does not inspect the document contents. After a reversal, the demo requires a new dated form when it cannot prove the conditions for lawful reuse. See [FCA SFHDF guidance](https://www.fca.gov/bank-oversight/guidance-faqs/flood-insurance).
- DL-27 uses the current notice scope and an actual, matching receipt. DL-28 uses sufficient current policy evidence for the named duty. A confirmed building outside the special flood hazard area does not reopen another building's notice. Retain past evidence and dates. DL-30 uses the existing request and consumer occurrence model.
- Local preflight passed 1,325 integrated checks, 38 protected and focused browser checks, and 30 of 30 system-test cases. The unchanged plan gate is separate.

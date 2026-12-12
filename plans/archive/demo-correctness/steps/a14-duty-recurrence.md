---
id: a14-duty-recurrence
status: done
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
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-10T13:23:37Z"
evidence: gate passed 2026-12-10 (driver-verified)
---

# Open a new duty when a change makes one

## Read first

- `plans/archive/demo-correctness/reference/owner-decisions.md`, row D-10. `docs/spec/issues/s01-spec-revision-3-code-followups.md`, item 1.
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
- Local preflight passed 1,328 integrated checks, 38 protected and focused browser checks, and 30 of 30 system-test cases. The unchanged plan gate is separate.
- Native attempt 1 at `39bdf5d56f89` passed 25 focused tests. The full check reported 3,840 passed, 23 subtests passed, seven failures and 43 setup errors. The portfolio still used a generic determination note, the events screen did not recognize the internal flood registry actor, and the AT-15 fixture still recorded generic policy evidence. The existing AT-15 underinsured variant separately expected DL-28 to be met with $150,000 against a required $250,000; no assertion was changed pending the owner's decision. G-05 still independently reports the amount shortfall. The unchanged native gate did not merge the candidate.
- The retry gives the booked-home and uninsured-flood scenarios fictional SFHDF documents and records their linked acts using the public operations. The uninsured case still does not supply insurance. Both registry events display as system actions while retaining the actual registry actor in the event log. The affected demo and delegation suite passed 57 checks, the subsequently added exact-evidence regression passed separately, and the original system run passed all 30 cases again. The DL-28 status question in AT-15 remains separate from those repairs. [Flood coverage rule](https://www.ecfr.gov/current/title-12/chapter-VI/subchapter-B/part-614/subpart-S/section-614.4930).
- While review was held, native attempt 2 recorded 3,891 tests and 23 subtests passing, with only the unchanged AT-15 underinsured expectation failing. On 2026-12-10 the owner authorized the one expectation change. Inadequate policy coverage leaves DL-28 open. The adequate variant still requires `met`, and the separate `G05_FLOOD_COVERAGE_SHORT` assertion did not change. The exact AT-15 suite passed all 14 tests after the correction. The plan gate remains unchanged.

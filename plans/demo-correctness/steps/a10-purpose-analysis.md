---
id: a10-purpose-analysis
status: pending
depends_on: [a09-evaluation-type]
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
gate: python3 scripts/dev.py test tests/rules/test_ar01.py tests/acceptance tests/api -k purpose && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: claude
fallback: claude
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Ask for a new purpose analysis when the purpose allocation changes

## Read first

- `plans/demo-correctness/reference/owner-decisions.md`, row D-6 and its working reading. `plans/demo-correctness/reference/consumer-rule-corrections.md`, section 6.
- Specification section 5, AR-01, as step `a01-spec-decisions` wrote it; AT-20.
- `docs/spec/issues/systest-s04-purpose-analysis-stale.md`; system test case EC-15.

## Change

- Write the tests first. Give each new test a name that the `-k` expression of the gate selects. A gate that selects no test fails.
- An edit of the purpose allocation after an analysis is on file makes the analysis stale.
- With a stale analysis AR-01 answers `indeterminate`. The rules that read AR-01 follow.
- The product opens a task for the role that records the analysis. The task says in plain words what changed and what to do.
- A named person confirms the old analysis or records a new one. Then AR-01 answers again. The history keeps both analyses.
- Change case EC-15. Update the issue file.

## Done when

- After an edit that makes consumer use primary, the work list has the task, and AR-03 answers only after the new analysis.
- An edit that does not change the allocation opens no task.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

## Resume notes

(none)

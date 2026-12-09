---
id: s02-intake
status: pending
depends_on: [a02-spec-followups]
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
gate: python3 scripts/dev.py test tests/api/test_applications.py tests/services tests/web -k 'complete or completeness' && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: claude
fallback: claude
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Stop an empty file from entering underwriting

## Read first

- `plans/demo-correctness/plan.md`, the row of this finding in "Findings that change the demo" ("Empty intake").
- `docs/spec/issues/s01-spec-revision-3-code-followups.md`, item 11.
- `plans/demo-correctness/reference/consumer-rule-corrections.md`, section 4.

## Change

At the shared mark-complete operation check the linked party and credit request. State each missing item. Exercise the four combinations through HTTP. Check the unchanged state, fact history, clocks and events after refusal. A file with both still follows the normal path. Keep the six-item TRID clock independent of this manual act.

## Done when

The API and the screen refuse the same empty file. The user sees which fact to add. Record the pre-fix 200/underwriting and the post-fix response.

## Record

Run the gate. Record the command, date and result in `evidence`. If work stops, record the next action below.

## Resume notes

(none)

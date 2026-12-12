---
id: s02-intake
status: done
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
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-09T19:13:11Z"
evidence: gate passed 2026-12-09 (driver-verified)
---

# Stop an empty file from entering underwriting

## Read first

- `plans/archive/demo-correctness/plan.md`, the row of this finding in "Findings that change the demo" ("Empty intake").
- `docs/spec/issues/s01-spec-revision-3-code-followups.md`, item 11.
- `plans/archive/demo-correctness/reference/consumer-rule-corrections.md`, section 4.

## Change

At the shared mark-complete operation check the linked party and credit request. State each missing item. Exercise the four combinations through HTTP. Check the unchanged state, fact history, clocks and events after refusal. A file with both still follows the normal path. Keep the six-item TRID clock independent of this manual act.

## Done when

The API and the screen refuse the same empty file. The user sees which fact to add. Record the pre-fix 200/underwriting and the post-fix response.

## Record

Run the gate. Record the command, date and result in `evidence`. If work stops, record the next action below.

- On 2026-12-09, repeated the baseline HTTP probe with the same test fixtures at candidate `07323da`. The same completion request now returned `409`, with "Add a linked party and a credit request before marking the application complete." The file stayed `received`. Snapshots of facts, events and deadlines were equal before and after the refusal.
- The worker's focused tests passed, including two tests of the independent TRID clock. The full driver gate also checks the API and screen results before it marks the step done.

## Resume notes

- Pre-fix check on `main` at `b58b3e8` on 2026-12-09. The local test API with an isolated synthetic database returned `200` and `received` for `POST /api/v1/applications` with only `channel`. `POST /api/v1/applications/{id}/complete` then returned `200` and `underwriting`. It added an EV-04, two state changes, a `completed_at` fact and DL-08 clock rows. The managed worker sandbox timed out before the first response. The same API fixture outside that sandbox produced the results above.
- Preserve the existing tests of duplicate completion, work lists and role screens. Supply valid party and request fixtures where a test needs a successful completion. Do not remove the assertions that test those behaviors. Add distinct refusal cases for neither, only party and only request, with no resulting state, fact, clock or event changes.

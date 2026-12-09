---
id: a15-notice-followups
status: pending
depends_on: [a14-duty-recurrence]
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
gate: python3 scripts/dev.py test tests/notices tests/services tests/api -k 'denial_reason or narrative or report_received' && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: claude
fallback: claude
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Finish three small follow-ups of the notices and the decision record

## Read first

- `docs/spec/issues/s01-spec-revision-3-code-followups.md`, items 6 to 8.
- `docs/spec/issues/d04-scorecard.md`, `docs/spec/issues/d01-bureau.md` and `docs/spec/issues/c10-notices-rest-n07-model-clause-compare.md`.
- `plans/demo-correctness/records/issue-dispositions.md`: the issues that it gives to this step.

## Change

- Write the tests first. Give each new test a name that the `-k` expression of the gate selects. A gate that selects no test fails.
- Give each key-factor code of `DenialReason` its HMDA code and its sample form words. The register and the notice of action read them.
- A credit narrative that a person writes before the decision has that person as its source, not `system_derived`.
- Add an event type for the receipt of a credit report, and record it when a report arrives.
- Build each other issue that `issue-dispositions.md` gives to this step.
- Update the issue files.

## Done when

- Each denial reason maps to one HMDA code in a test.
- The fact history of a narrative names its writer.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

## Resume notes

(none)

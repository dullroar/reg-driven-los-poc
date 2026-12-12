---
id: a15-notice-followups
status: done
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
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-10T13:51:27Z"
evidence: gate passed 2026-12-10 (driver-verified)
---

# Finish three small follow-ups of the notices and the decision record

## Read first

- `docs/spec/issues/s01-spec-revision-3-code-followups.md`, items 6 to 8.
- `docs/spec/issues/d04-scorecard.md`, `docs/spec/issues/d01-bureau.md` and `docs/spec/issues/c10-notices-rest-n07-model-clause-compare.md`.
- `plans/archive/demo-correctness/records/issue-dispositions.md`: the issues that it gives to this step.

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

- Test-first commits `39be704`, `7f347b7` and `7f82c12` produced 16 intended failures and 12 passing controls in the combined selection. The misses were five FIG mappings, two FIG Other or category-order checks, six N-07 text checks, and three missing or wrong credit evidence records.
- FIG reads ranked reasons actually adopted by the decision for the request, not reasons present in a bureau report. The mapping version is retained with row evidence. Code 3 for the nine synthetic credit-history factors is a project reading. The filing guide distinguishes codes 6, 7 and 8. Broad legacy reasons stay for review. Code 9 needs the actual specific text of each represented Other reason. Locked rows and sent notices do not change. See the [2027 FIG](https://ffiec.cfpb.gov/documentation/fig/2027/overview) and [Regulation B](https://www.consumerfinance.gov/rules-policy/regulations/1002/9/#b-2).
- A draft and any new decision copy name the author in `collected_by` with source `staff_observed`. A prior draft's recorded history stays intact. The receipt of a synthetic credit report is one event in its originating application, in the same transaction as the report and score. The event carries the actual pull time, identifiers and source, not the score or tax ID.
- N-07 version 3 clarifies escrow cadence, duration and the insurer payment. The source check does not complete the deferred human comparison in c10.
- On 2026-12-10 independent preflight passed 45 gate-selected tests, 1,249 integrated notice, service, API and report tests, and 30 of 30 external HTTP cases (1,198 API calls). Catalog, parameter, rule reads, issues, parity, generated documentation and context checks passed. The unchanged driver gate runs separately.
- Native attempt 1 passed 3,927 tests and 23 subtests. Its single failure was the old catalog assertion that the human draft uses class D to prevent generic writes. The draft is class E evidence under section 0.2, not a computation. The retry verifies that class and preserves the separate refusal of both generic write sources, the decision's existing catalog assertions, and the F-3 rule for genuinely derived facts. The native catalog and narrative suites passed all 34 tests after this correction. No gate command changed.

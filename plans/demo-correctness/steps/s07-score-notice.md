---
id: s07-score-notice
status: pending
depends_on: [s06-score-duty]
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
gate: python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: claude
fallback: claude
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Send the right notice to each consumer

## Read first

- `plans/demo-correctness/plan.md`, the row of this finding in "Findings that change the demo" ("Two consumers or two requests").
- `plans/demo-correctness/reference/consumer-rule-corrections.md`, sections 7 and 8, and `plans/archive/role-pilot/reference/reg-v-1022-72-74.txt`.
- `docs/spec/issues/s01-spec-revision-3-code-followups.md`, items 3 to 5, 10 and 17.
- Specification section 8 (the notices).

## Change

Implement s01 items 3–5, 10 and 17 against §§ 1022.73–.75 and 15 USC 1681m(a). Separate score-bearing pricing notices by recipient. A joint score-free pricing notice requires a shared address and both names. Give each consumer a separate exception disclosure. Test the § 1022.74(f) prerequisites, including whether a score came from another agency. Use the correct § 609(g) timing for (d) and the distinct (f) timing. Reconcile reports named by the decision with legacy flags without disclosing another consumer's scores. If provenance is ambiguous, flag review before producing a misleading notice.

## Done when

Use two consumers, two different scores and one score-unavailable case. Compare each stored communication and receipt with the person, request and time. Exercise an adverse decision using a report plus a second flagged report. Test send, retry and preview. The ordinary single-borrower walk still works.

## Record

Run the gate. Record the command, date and result in `evidence`. If work stops, record the next action below.

## Resume notes

(none)

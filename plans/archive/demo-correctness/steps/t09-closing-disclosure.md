---
id: t09-closing-disclosure
status: done
depends_on: [t08-loan-estimate]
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
gate: python3 scripts/dev.py test tests/notices tests/services tests/deadlines tests/api -k 'closing_disclosure or cash_to_close or corrected' && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-12T01:16:50Z"
evidence: gate passed 2026-12-12 (driver-verified)
---

# Build the content of the Closing Disclosure and compare it with the Loan Estimate

## Read first

- `plans/archive/demo-correctness/reference/trid-closing-disclosure.md`: the table of content items, the cash-to-close comparison and the changes that need a new waiting period.
- Section 8 of the specification: the content table of the Closing Disclosure. DL-05 and DL-06.
- The record of step `t08-loan-estimate`.

## Change

- Write the tests first. Give each new test a name that the `-k` expression of the gate selects. A gate that selects no test fails.
- Build the content of the Closing Disclosure as data, in the same way as the Loan Estimate.
- Build the "Calculating cash to close" comparison: for each line the amount of the last Loan Estimate, the final amount and the statement of the change.
- When a Closing Disclosure is corrected, decide from the data if the change needs a new waiting period: the APR is outside its tolerance, the loan product changed, or a prepayment penalty was added. DL-06 opens from that result. A user does not choose it.
- The template prints each item and has the same first line as the Loan Estimate template.
- One test looks for each content item in the stored notice of a demonstration loan.

## Done when

- A corrected disclosure with an APR that moved by more than the tolerance opens a new waiting period. A change of a fee alone does not.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

- 2026-12-11 local time: The driver ran the full gate above on `bee8d3e` and merged it at `0098065`. The first attempt passed 78 selected tests, 4,868 full-suite tests, 23 subtests, all 56 HTTP cases (2,638 API calls), and the static checks. The front matter records the driver date in UTC.
- The two sent home purchase disclosures retain the executed terms, exact settlement figures, delivered estimate identity, and displayed comparison amounts. The escrow correction test uses a documented $290 monthly payment, $1,740 initial deposit and −$265 aggregate adjustment without a new wait.
- The dated APR tests prove that a $100 fee change stays within tolerance and a $20,000 fee change starts DL-06 on receipt. The tests also cover the mortgage finance-charge tolerance, actual schedule changes and the post-consummation boundary. A paid tolerance refund needs its own evidence, separate from the calculated cure.
- For T10, read the stored structured disclosure and its settlement charge allocations. Leave historical summary rows and transactions without enough actual evidence subject to the HMDA guide's applicability and review rules. The [scope issue](../../../../docs/spec/issues/t09-closing-disclosure-evidence-limits.md) records the conditional content that still needs evidence.

## Resume notes

- Use the Closing Disclosure row of the [primary source check](../records/t-source-audit.md). The APR redisclosure test is actual inaccuracy under § 1026.22, including the mortgage rules. A fee change alone can cause it.
- Preserve T04's request-scoped provisional and locked tolerance results. In actual initial or corrected disclosures, preserve the unrounded itemized charge amounts and record `specific_lender_credits` and `general_lender_credits` when established. T04 reads these to validate revisions. The notice must distinguish the excess, remaining refund and evidence of a refund already given. See [the T04 review cases](../../../../docs/spec/issues/t04-tolerance-review-boundaries.md).

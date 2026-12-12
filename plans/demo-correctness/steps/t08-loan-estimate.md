---
id: t08-loan-estimate
status: done
depends_on: [t07-escrow-estimate]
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
gate: python3 scripts/dev.py test tests/notices tests/services tests/api -k loan_estimate && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-12T00:23:53Z"
evidence: gate passed 2026-12-12 (driver-verified)
---

# Build the content of the Loan Estimate

## Read first

- `plans/demo-correctness/reference/trid-loan-estimate.md`: the table of content items.
- Section 8 of the specification: the content table of the Loan Estimate.
- `src/los/notices/content.py`, `src/los/notices/templates/N-08-LE.txt.j2` and `src/los/services/disclosures.py`.

## Change

- Write the tests first. Give each new test a name that the `-k` expression of the gate selects. A gate that selects no test fails.
- Build the content of the Loan Estimate as data: one value for each item of the specification table that applies to the loan. An item that the loan does not need is absent, not empty.
- The template prints each item under the heading of its part. Its first line says that the document has the content of the Loan Estimate and not the page layout of the official form.
- The preview refuses when a required item has no data, and names the item and the fact.
- A revised Loan Estimate keeps the earlier versions and the reason of the revision.
- A sent notice never changes. The events that the send records stay as they are: the deadline engine reads them.
- One test looks for each content item in the stored notice of a demonstration loan.

## Done when

- For a fixed-rate purchase loan and an adjustable-rate refinance, each item of the specification table is in the content or has a recorded reason why it does not apply.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

## Resume notes

- Keep the request and fee identities and unrounded baseline amounts that T04 reads from each stored disclosure. On actual sent disclosures, capture `specific_lender_credits` and `general_lender_credits` when established, and retain the actual lock and offer facts separately. A construction-delay baseline can use `construction_reservation` and `construction_expected_settlement_on` only if the original notice really states them and the transaction has the documented construction facts. Do not fill missing fields in historical notices. See [the T04 review cases](../../../docs/spec/issues/t04-tolerance-review-boundaries.md).
- Read the T06 calculated payment and interest evidence and the T07 sourced escrow estimate where applicable. Use exact values in the saved data. Follow the Loan Estimate rounding rule for each displayed line, including the sum of rounded cost lines. Keep the aggregate escrow adjustment out of the Loan Estimate. Record the date issued from actual delivery or mailing and keep prior sent versions and their events.

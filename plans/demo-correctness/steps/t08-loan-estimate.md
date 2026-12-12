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

### 2026-12-11 supervised checkpoint

- T08 remains pending. The reviewed checkpoint is `2b6deb5` on `step/demo-correctness/t08-loan-estimate` in the existing step worktree. No full driver gate attempt was spent. The first 56 steps are already verified through T07. Check [the primary-source record](../records/t-source-audit.md#2026-12-11-loan-estimate-source-check) before changing the disclosure.
- The fixed purchase and adjustable refinance save structured evidence. The demo rebuild passed, all 56 HTTP system cases passed (2,637 calls), and all four changed HTTP cases passed again after their sale prices were separated from appraisals. A separate hosted batch passed 87 tests for the unchanged timing, tolerance, consummation, portfolio, report, screen-route and headless booking assertions.
- The exact checkpoint's focused notice/service/API diagnostic passed 70 tests and failed exactly the two protected Loan Estimate presentation tests in `tests/notices/test_n04_n11.py`. With the correct fictional inputs in place, the first-line LE parameter expects the old summary disclaimer. The other test expects the old decimal formatting and summary-only fee and date text. The Closing Disclosure parameter passes. The diagnostics are retained in `/tmp/los-t08-review.WxfajgiA/`, including `final-checkpoint.out`.
- The estimate prints one aggregate lender credit and preserves the exact specific and general components. A credit-based revision that does not meet T04's existing text evidence check still goes to review. The candidate records this in `docs/spec/issues/t08-credit-revision-row.md`. Do not substitute rounded amounts for its exact baseline.
- Next action needs the owner's decision on replacing only those two Loan Estimate presentation checks. Keep the expected loan and fee amounts, exact stored fee IDs and tolerance classes, and the underlying dates. Test the new first line, section placement and rounded display, separate lock and offer, and unchanged Closing Disclosure/send/receipt/deadline assertions. Do not launch T08's full gate or start T09 while those presentational requirements conflict.

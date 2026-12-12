---
id: t10-hmda-cost-fields
status: done
depends_on: [t09-closing-disclosure]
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
gate: python3 scripts/dev.py test tests/reports tests/api -k 'hmda or lar' && python3 scripts/trace.py require 119 && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-12T01:54:31Z"
evidence: gate passed 2026-12-12 (driver-verified)
---

# Feed the HMDA cost fields from the Closing Disclosure

## Read first

- `plans/archive/demo-correctness/reference/trid-closing-disclosure.md`: the section on the HMDA data points. `plans/archive/role-pilot/reference/hmda-lar-fields.md`. `plans/archive/demo-correctness/reference/hmda-fig-edits.md`: the edits on the cost fields.
- The record of step `s11-fig-layout`: the positions that wait for the cost fields.
- `src/los/reports/hmda.py`.

## Change

- Write the tests first. Give each new test a name that the `-k` expression of the gate selects. A gate that selects no test fails.
- The register reads the total loan costs, the origination charges, the discount points, the lender credits, the interest rate and the prepayment penalty term from the content of the Closing Disclosure, as the specification says.
- A loan with no Closing Disclosure, or an action that the guide exempts, gets the code that the guide gives.
- Run the edits of the note on these fields.
- Remove the row 119 from `docs/spec/deferred.csv`. Change the row 120 if this step changes what is not built.

## Done when

- The register row of an originated demonstration loan has each cost field equal to its Closing Disclosure.
- The register row of a denied application has the code of the guide in each cost field.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

- 2026-12-11 local time: The driver ran the full gate above on `f462a5a` and merged it at `ca37ffa`. The first attempt passed 140 selected tests, trace 119, 4,881 full-suite tests, 23 subtests, all 56 HTTP cases (2,638 API calls), and the static checks. The front matter records the driver date in UTC.
- The booked-home row uses its verified original Closing Disclosure. The denied row reports `NA` and retains source evidence of its proposed no-penalty terms. A distinct April correction supplies a $75 lender credit on the annual file. The locked Q1 row and source lineage remain byte-identical.
- The 2026 and 2027 checks run V672–V678, Q615 and Q616. The 2027 quality edits allow equality between applicable nonzero origination or points amounts and total costs. The 2026 quality edits use a strict greater-than comparison. [2026 FIG](https://ffiec.cfpb.gov/documentation/fig/2026/overview) · [2027 FIG](https://ffiec.cfpb.gov/documentation/fig/2027/overview)
- For T11, keep the as-reported FIG value separate from the underwriting calculation and capture the decision's input versions. Annual CD selection changes only the applicable cost and term columns. The [scope issue](../../../../docs/spec/issues/t10-hmda-cost-evidence-limits.md) records the cases that still need evidence.

## Resume notes

- Use the HMDA row of the [primary source check](../records/t-source-audit.md). Do not copy screen display values without applying the register data point's rules, including when a Closing Disclosure is absent.

---
id: t11-dti
status: done
depends_on: [t10-hmda-cost-fields]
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
gate: python3 scripts/dev.py test tests/calc tests/services tests/reports tests/api -k 'dti or debt_to_income or residual' && python3 scripts/trace.py require 038 && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-12T02:36:52Z"
evidence: gate passed 2026-12-12 (driver-verified)
---

# Compute the debt-to-income ratio and residual income

## Read first

- `plans/archive/demo-correctness/reference/ability-to-repay-qm.md`: the sections on the payment calculation, on the ratio, and on the HMDA data point.
- The text of the specification on requirement 038, as step `t02-spec-atr` wrote it.
- Specification section 3.6; `src/los/services/underwriting.py`.

## Change

- Write the tests first. Give each new test a name that the `-k` expression of the gate selects. A gate that selects no test fails.
- Record the monthly debt obligations and the monthly income of the consumers, each with its source and its verification record.
- Compute the ratio and residual income as the specification says, with the payment that the ability-to-repay rule demands. Use `Decimal`.
- The ratio is a derived fact with its inputs. The underwriting page shows it with its parts.
- The HMDA register reads the ratio, or the code of the guide when no ratio applies.
- Remove the row 038 from `docs/spec/deferred.csv`.

## Done when

- A test with a monthly income of 6,000 USD and monthly debt of 2,100 USD gives 35 percent.
- An unverified income source does not count, and the page says why.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

- On December 11, 2026 local time, the driver ran the full gate above on `cd0bfbf` and merged it at `d1f0ded`. The second attempt passed 13 selected tests, trace 038, 4,895 suite tests, 23 subtests, all 56 HTTP cases (2,640 API calls), and the static checks. The front matter uses UTC.
- The first full gate on `b2faaba` logged 20 failures. The HMDA DTI projection did a second decision lookup that broke denial-reason and score fixtures. The two DTI operations also needed role declarations. Reusing the already scoped decision evidence and declaring the operation roles passed 50 targeted checks before the full retry. The original log is preserved in the driver runtime at `logs/gate-t11-dti-attempt-1-b2faaba.out`.
- The booked-home decision records its exact calculation ID and relies on 29.80% DTI. The underwriting page shows verified components, excluded unverified income, and residual income. The register uses that immutable decision's ratio. An unrelated RESPA fact change leaves the calculation current, while a changed loan amount makes it stale.
- T12 can reuse the DTI calculation and source versions as evidence. It also needs supporting records for the remaining factors and an authorized person's recorded conclusion, with a fresh check against offer and executed terms. See the [implementation limits](../../../../docs/spec/issues/t11-dti-evidence-limits.md).

## Resume notes

(none)

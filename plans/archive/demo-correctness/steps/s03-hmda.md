---
id: s03-hmda
status: done
depends_on: [s02-intake]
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
gate: python3 scripts/dev.py test tests/rules/test_ar08.py tests/api tests/web -k 'hmda or agricultural_property' && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-09T19:21:48Z"
evidence: gate passed 2026-12-09 (driver-verified)
---

# Decide HMDA coverage from loan purpose and property use

## Read first

- `plans/archive/demo-correctness/plan.md`, the row of this finding in "Findings that change the demo" ("Farmhouse").
- `plans/archive/demo-correctness/reference/consumer-rule-corrections.md`, section 1.
- Specification section 5, AR-08 and AR-07.

## Change

AR-01 gives the purpose of the proceeds. Record the primary use of the real property securing the dwelling, with its evidence and effective date. Reuse an existing fact only if its meaning fits. Under comment 3(c)(9)-1 either agricultural test can exclude. Do not infer the land use from a mailing address or a borrower's occupation. Preserve AR-07's independent monitoring and valuation decisions. Supply the fact for the illustrated portfolio. Leave an unknown fact unresolved when it can change the result.

## Done when

With other facts fixed, consumer-purpose credit secured by a home on a working farm is excluded. A home on residential land is reportable for the demo reporter. Agricultural proceeds on residential land are excluded. A missing decisive property fact asks for evidence. Re-evaluation updates the register and the mark.

## Record

Run the gate. Record the command, date and result in `evidence`. If work stops, record the next action below.

## Resume notes

- Read the AR-08 property-use fact definition added by a02. Do not substitute `agricultural_land`, which implements a different FCA test. Count an absent value as unresolved only when it can change the result.
- The current dwelling helper returns on the first known dwelling. The property-use test must evaluate all securing dwellings. Test residential plus agricultural, residential plus unknown, and a non-dwelling farm parcel in both relevant link orders. A known independent exclusion does not wait for unrelated missing facts. Keep the existing AR-07 tests and include a case in which HMDA is excluded but Regulation B still applies.
- Check the synthetic residential-use inputs in seed scenarios s01, s06, s09 and s10, the demo portfolio and shared system-test fixtures. Supply explicit use evidence where the fictional case supports it. Do not default missing field values to residential. Rebuild a draft after the applicable facts change. Do not change a locked register snapshot.

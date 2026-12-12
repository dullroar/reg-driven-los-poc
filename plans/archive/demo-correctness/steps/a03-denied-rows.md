---
id: a03-denied-rows
status: done
depends_on: [s08-rights]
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
gate: python3 scripts/dev.py test tests/deadlines tests/api tests/reports -k 'denied or withdrawn or reversed' && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-09T21:24:08Z"
evidence: gate passed 2026-12-09 (driver-verified)
---

# Give seven deadline rows their status after a denial or a withdrawal

## Read first

- `plans/archive/demo-correctness/reference/owner-decisions.md`, row D-7. `plans/archive/demo-correctness/reference/fca-duties-flood-territory-rights.md`, section A.
- Specification section 7.2: the text that step `a01-spec-decisions` wrote for DL-17, DL-26, DL-27, DL-28, DL-29, DL-33 and DL-34.
- The record of step `s08-rights`: the place where the status changes after a denial, a withdrawal and a reversal.

## Change

- Write the tests first. Give each new test a name that the `-k` expression of the gate selects. A gate that selects no test fails.
- Build the status of each of the seven rows as the specification says. Use the mechanism of step `s08-rights`. Do not add a second mechanism.
- A row that becomes `not_applicable` leaves the work list and keeps its history. A row that stays due stays on the work list.
- A reversed denial opens again each row that the specification names.
- The compliance mark of each regime (`hpml`, `flood`, `territory`, `lending_limit`) reads the new statuses.

## Done when

- For each of the seven rows, one test for a denial, one for a withdrawal and one for a reversed denial prove the status that the specification gives.
- The dashboard mark of a denied application shows no missed deadline for a duty that no longer exists.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

- 2026-12-09: The seven rows use the same final-action policy as s08. A canceled future duty leaves the active work list and does not count as a present breach. A prior met or missed row stays on file. Proof of a loan, an advance or a possible binding commitment keeps the duty under review instead of assuming no extension from the application state.
- After a reversal, prior evidence remains on file but cannot meet a fresh occurrence without a supported match. A fresh documented act can meet the current duty. The [prior flood evidence issue](../../../../docs/spec/issues/a03-prior-flood-proof.md) records what the existing records do not prove. The [federal statute](https://www.govinfo.gov/content/pkg/USCODE-2024-title42/html/USCODE-2024-title42-chap50-subchapIII-sec4104b.htm) and [interagency Q&A](https://www.govinfo.gov/content/pkg/FR-2022-05-31/html/2022-10414.htm) limit reuse of a prior flood determination. A recent date alone is not proof.
- The exact focused gate selected and passed 72 tests. They cover all seven rows after denial, withdrawal and reversal, a preserved lending-limit duty, retained evidence, and the work list and dashboard. All 30 system cases passed. The driver records the full gate separately.

## Resume notes

(none)

---
id: d04-form-polish
status: done
depends_on: [d03-application-lists]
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
  - docs/job-aids
lane: none
gate: python3 scripts/dev.py test tests/web tests/api -k 'change_user or choose or no_date or pick_list or rate_type or confirm or exclusions or sorted or collapse' && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-11T16:55:02Z"
evidence: gate passed 2026-12-11 (driver-verified)
---

# Make the forms and lists easier to read and safer to use

## Read first

- `plans/archive/role-pilot/records/container-audit.md`, the list "Ideas for the owner (not built)": ideas 7, 8, 10, 11 and 12.
- `plans/archive/role-pilot/reference/screen-standard.md`. `data/reference/terms.csv` and `scripts/check_terms.py`.

## Change

- Write the tests first. Give each new test a name that the `-k` expression of the gate selects. A gate that selects no test fails.
- The top bar has a "Change user" link.
- The first choice of a dropdown is "Choose", not "Not recorded". An empty date cell says "No date set".
- The coverage type, the CECL segment and the Call Report category are pick-lists. The pricing form shows only the fields of the rate type that the user chose.
- The lock of the HMDA register and the record of an exclusion ask the user to confirm. A page lists the documented exclusions.
- The applications list sorts by number. Repeated "Determinations changed" rows of the history collapse into one row that the user can open. The dashboard shows its count once.
- A new word on a screen needs a row in `data/reference/terms.csv`. Make the glossary again with `python3 scripts/check_terms.py --write-glossary`.

## Done when

- A test for each of the changes above finds it in the page.
- `python3 scripts/check_terms.py docs/job-aids docs/glossary.md src/los/web/templates` passes.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

- 2026-12-11: The driver ran the full gate above on `454c1ce`. It passed 39 focused tests, 4,569 full-suite tests, 23 subtests, and all 56 HTTP system cases. The scope and secret checks passed.
- For the Loan Officer walk, choose the rate type and select **Show fields** before filling in the pricing terms. On the HMDA register, select **Confirm the exclusion** or **Confirm the lock** before submitting the corresponding form. These confirmations are in the browser and do not change the API.
- The exclusion list is a live list. Its records do not identify a quarter or a locked snapshot. The booking choices are examples from this demonstration. Empty date cells show **No date set**, but a sent notice has a required date and uses its original formatter.

## Resume notes

(none)

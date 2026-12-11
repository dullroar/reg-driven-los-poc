---
id: d03-application-lists
status: done
depends_on: [d02-tasks-and-actions]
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
gate: python3 scripts/dev.py test tests/web tests/api -k 'fees_list or documents_list or policies or contact or recipient or job_summary' && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-11T16:19:11Z"
evidence: gate passed 2026-12-11 (driver-verified)
---

# List on the application what the product recorded, and name the applications behind a count

## Read first

- `plans/archive/role-pilot/records/container-audit.md`, the list "Ideas for the owner (not built)": ideas 4, 13, 14 and 15.
- `plans/archive/role-pilot/reference/screen-standard.md`.
- The application pages in `src/los/web/templates/applications/` and the daily job summary.

## Change

- Write the tests first. Give each new test a name that the `-k` expression of the gate selects. A gate that selects no test fails.
- The application page lists the charged fees, the recorded documents and verification requests, the insurance policies and the booked classification.
- The Customer Service Representative sees the contact data of each party. The page shows the current recipient of a notice after the user records it.
- The summary of the daily job names each application behind "Missed legal deadlines", with a link.
- The home table of the Appraiser shows the application number and the principal applicant. Build it if it is absent.
- Each list reads an operation. Add an operation where none gives the data.

## Done when

- A test of each list finds a recorded item on the page of the demonstration application that has it.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

- 2026-12-11: The driver ran the full gate above on `1c48759`. It passed 18 focused tests, 4,553 full-suite tests, 23 subtests, and all 56 HTTP system cases. The scope and secret checks passed.
- The application lists documents explicitly recorded for it. Do not infer ownership of older standalone documents from restricted evidence links. The contact read is available to the Customer Service Representative and the Examiner under the role matrix.
- The daily job lists the applications from the legal deadline rows that this run marked missed. It excludes warnings and earlier misses. Booked classifications show plain words. The appraiser work list already showed the application number and principal applicant.

## Resume notes

(none)

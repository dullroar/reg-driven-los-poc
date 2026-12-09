---
id: k01-walk-findings
status: done
depends_on: [j01-aid-loan-officer, j02-aid-customer-service-rep, j03-aid-credit-analyst, j04-aid-appraiser, j05-aid-compliance-specialist, j06-aid-examiner, j07-aid-other-roles, h02-feedback, h04-container, e05-hmda-lar-file]
touches:
  - src/los
  - tests
  - data/demo
  - data/reference
  - docs/job-aids
  - docs/spec/issues
  - plans/archive/role-pilot/records
  - data/reference/system_tables.d/k01-walk-findings.csv
  - tests/api/operation_roles.d/k01-walk-findings.csv
lane: none
gate: python3 scripts/dev.py run -- python tools/capture_screens.py --all && python3 scripts/dev.py run -- python tools/capture_screens.py --check && python3 scripts/check_ste.py docs/job-aids && python3 scripts/check_terms.py docs/job-aids && ! grep -rl "Known problem:" docs/job-aids --include=*.md && python3 scripts/check_api_parity.py && python3 scripts/check_issues.py && python3 test-cases/run.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-08T16:40:56Z"
evidence: gate passed 2026-12-08 (driver-verified)
---
# Repair the defects that the job aid walks found, and complete the job aids

## Why

Each job aid step did the work of one role in a browser. Where the product was wrong, the step could not repair it: it wrote a finding and a line "Known problem:" in the job aid. This step repairs the findings.

## Read first

- Each file `plans/archive/role-pilot/records/walk-findings-*.md`.
- `plans/archive/role-pilot/reference/screen-standard.md`.
- The job aid and the walk that each finding names.

## Change

- Make one list of the findings in `plans/archive/role-pilot/records/walk-findings.md`: the finding, the job aid, the severity, and the state. Put equal findings together.
- For each finding: write a test that fails because of it, repair the product in the smallest way, then complete the task in the walk and in the job aid and remove the line "Known problem:".
- Add the links to the compliance file: from the reasons of the compliance dashboard and from the application page (the record of step `e03-compliance-file` gives the address).
- A finding that needs a decision of the owner, or a change of the specification, is not for this step. Write an issue file, keep the task of the job aid short of that point, and say in the job aid in one plain sentence what the product does not do. Then the line "Known problem:" goes too.
- Run each walk again: `python3 scripts/dev.py run -- python tools/capture_screens.py --all`. Each image is new.
- If there is no finding, write that in the list and run the gate.
- **Owner decision (2026-12-07): a denial notice that is due shows on a work list.** Step `c05-work-lists` treats a `denied` application as final, so the section `representative` of `worklists.mine` does not show a notice of action (or another notice, disclosure or copy) that is still due on a denied or withdrawn application. A legal deadline does not end with the decision. Show each open legal deadline that ends with a notice, a disclosure or a copy (`NOTICE_STOPS` and `NOTICE_RULES` in `src/los/reports/worklists.py`) for each application, also a denied or withdrawn one, until the row is `met` or `missed`. Write the test first (a denied application with an open notice of action is on the list; after the send it is not). Add it to the list of findings.

## Do not change

- A gate, a control or a rule to make a walk pass. The expected results of `test-cases/`. The `gate` command.

## Done when

- No job aid holds a line "Known problem:".
- Each walk passes on a new demonstration database.
- The gate passes.

## Record

(none yet)

## Resume notes

Date: 2026-12-08. No job aid holds a line "Known problem:". Each walk passes.
The step is not complete: some low text findings stay open.
The state of each finding is in `plans/archive/role-pilot/records/walk-findings.md`.

### What remains

1. The text findings under "Open text findings" in the list. For each one: write a test that fails, then repair.
2. Three repairs of text have no test of their own. The list marks them "no test".

### Decisions to check

- No demonstration data changed for the closing tasks. The walk `other-roles` records what `A-2027-0015` misses
  on the screens, then closes, funds and books it.
- The application page has two new links: "Lien record" and "Add: Insurance policy".
- An open task now gets a new title when the missing fact changes (`src/los/workflow/tasks.py`).
- Some error messages of the API changed their text.
- Issue `k01-walk-findings-denied-closing-duties` has an effect on the owner decision of 2026-12-07: an open
  duty "before closing" of a denied application can stay on a work list.
- Issue `k01-walk-findings-late-copy-status`: the step did not build the more restrictive reading. It changes
  compliance marks, so the owner must decide.
- Two page tests changed their expected text, because a repair changed the page: `tests/web/test_admin.py`
  (two counts of missed deadlines) and `tests/web/test_reports.py` (the page now takes a typed quarter).
- The monitoring form gives the aggregate categories of ethnicity and race only. The category codes are the
  ones that the demonstration data already used. The institution has not approved a code list.
- The results of `why.attribute`, `applications.get`, `notices.applicable`, `deadlines.list` and the daily job
  have new keys. The docstring of `why.attribute` does not name its new key `rule_citations`.
- `gen_api_docs.py --check` says that `docs/api.md` and `docs/openapi.json` are stale. The table misses
  operations of earlier steps. These files are not in `touches`, so this step did not change them.

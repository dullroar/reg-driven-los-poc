---
id: j07-aid-other-roles
status: done
depends_on: [g05-capture-tool, g04-demo-portfolio-compliance, t01-terms, t05-screens-decision, t06-screens-closing, t08-screens-reports-admin]
touches:
  - docs/job-aids/Job Aid-Other Roles.md
  - docs/job-aids/walks/other-roles.json
  - docs/job-aids/images/other-roles
  - plans/archive/role-pilot/records/walk-findings-other-roles.md
  - data/reference/system_tables.d/j07-aid-other-roles.csv
  - tests/api/operation_roles.d/j07-aid-other-roles.csv
lane: none
gate: python3 scripts/dev.py run -- python tools/capture_screens.py --walk other-roles && python3 scripts/check_ste.py "docs/job-aids/Job Aid-Other Roles.md" && python3 scripts/check_terms.py "docs/job-aids/Job Aid-Other Roles.md" && test -s plans/archive/role-pilot/records/walk-findings-other-roles.md && python3 scripts/check_context.py
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-08T11:22:46Z"
evidence: gate passed 2026-12-08 (driver-verified)
---
# Write the job aid of the Other Roles, with its walk and its images

## Why

The owner wants a job aid for each job role, with one image or more for each main screen. The reader is a person who does this job at a lender and is not technical.

## The role

Four other roles finish a loan: the approver, the closer, the funding authorizer and the funding releaser. The administrator sets the demonstration clock and the parameters. A tester of another role needs these acts to take one loan to the end. This job aid is short: one task for each act.

Sign in as the user that each task names.

## Read first

- `plans/archive/role-pilot/reference/screen-standard.md`, all parts. Part 6 gives the form of a job aid.
- `plans/archive/role-pilot/reference/decisions.md`, D-1, and `plans/archive/role-pilot/reference/role-matrix.md`: what this role may and may not do.
- `docs/job-aids/README.md`: the form of a walk file and how to run a walk.
- `docs/glossary.md`.
- `data/demo/README.md` and the files in `data/demo/portfolio/`: the applications of the demonstration. Each walk starts from a new copy of them.
- Start the product and do the tasks yourself first: `python3 scripts/dev.py los demo --db var/aid.sqlite3 --port 8010`, then open `/start`.

## Change

- Write the walk `docs/job-aids/walks/other-roles.json` first. One task of the walk for each task of the job aid, in the same order, with the same acts. Store an image after the act that shows the result.
- Write `docs/job-aids/Job Aid-Other Roles.md` in the form of the standard. The tasks:

  1. Approver (`u-appr1`): approve a credit request that is over the authority of the analyst; approve an override as the second user.
  2. Loan Officer or Customer Service Representative: record that the applicant accepted the commitment. (One line, with a link to that job aid.)
  3. Closer (`u-closer`): read the check before closing, record the executed terms, consummate, book the loan.
  4. Funding Authorizer (`u-fauth`): authorize a disbursement.
  5. Funding Releaser (`u-frel`): release the disbursement, and see that the same user cannot authorize and release.
  6. Administrator (`u-admin`): move the demonstration clock one day and run the daily job; see a deadline change its status.
  7. Administrator: propose a new value of a parameter; the second administrator (`u-admin2`) approves it.

- The main screens of this role, each with one image or more: the decision screen of the approver, the closing page, the disbursements page, the booking page, the administration page.
- For each act that the product stops, say what the person sees, why (the rule in plain words and the citation that the screen shows) and what to do next.
- Write the part "What you cannot do in this role" from the role matrix, with the role that does each of those acts.
- Run the walk until it passes: `python3 scripts/dev.py run -- python tools/capture_screens.py --walk other-roles`. The images come from the walk.
- **When the product is wrong.** If a task cannot be done because of a defect of the product, or a screen breaks the standard, do not change the product: it is outside `touches`. Write the finding in `plans/archive/role-pilot/records/walk-findings-other-roles.md`: what you did, what you expected, what the product did, the address. Then end the task of the walk before the defect, and write in the job aid, under that task, one line "Known problem:" with a short text. Step `k01-walk-findings` repairs the product and removes the line.
- When you find no defect, the findings file holds the one line "No finding."

## Do not change

- The product, the portfolio and the tool. Files outside `touches`. The `gate` command.

## Done when

- The walk passes and makes each image that the job aid names.
- The job aid passes `python3 scripts/check_ste.py` and `python3 scripts/check_terms.py`.
- The gate passes.

## Record

- 2026-12-08: the gate command passed. The walk made 18 images. `check_ste.py`, `check_terms.py`, `check_context.py` and `capture_screens.py --check` found no problem.
- Findings F-1 to F-6 are in `plans/archive/role-pilot/records/walk-findings-other-roles.md`. F-1 and F-2 stop the tasks for the answer of the applicant, the consummation, the booking, the authorization and the release before the act.
- Step `k01-walk-findings` also adds the links to the job aids of the Loan Officer and the Customer Service Representative (note N-1).
- No new table and no new operation, so the two CSV files in `touches` are not necessary.

## Resume notes

(none)

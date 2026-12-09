---
id: j01-aid-loan-officer
status: done
depends_on: [g05-capture-tool, g04-demo-portfolio-compliance, t01-terms, d02-credit-report-screens, t09-entry-forms, e02-dashboard-screen]
touches:
  - docs/job-aids/Job Aid-Loan Officer.md
  - docs/job-aids/walks/loan-officer.json
  - docs/job-aids/images/loan-officer
  - plans/archive/role-pilot/records/walk-findings-loan-officer.md
  - data/reference/system_tables.d/j01-aid-loan-officer.csv
  - tests/api/operation_roles.d/j01-aid-loan-officer.csv
lane: none
gate: python3 scripts/dev.py run -- python tools/capture_screens.py --walk loan-officer && python3 scripts/check_ste.py "docs/job-aids/Job Aid-Loan Officer.md" && python3 scripts/check_terms.py "docs/job-aids/Job Aid-Loan Officer.md" && test -s plans/archive/role-pilot/records/walk-findings-loan-officer.md && python3 scripts/check_context.py
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-08T12:34:26Z"
evidence: gate passed 2026-12-08 (driver-verified)
---
# Write the job aid of the Loan Officer, with its walk and its images

## Why

The owner wants a job aid for each job role, with one image or more for each main screen. The reader is a person who does this job at a lender and is not technical.

## The role

The loan officer owns the relationship with the customer. Many Farm Credit institutions call this role Financial Services Officer (FSO). The loan officer takes an application, prices the credit request, says when the application is complete, orders the valuation, follows the legal deadlines, and gives the notices and disclosures to the applicant.

Sign in as Olivia Oakridge (`u-officer`).

## Read first

- `plans/archive/role-pilot/reference/screen-standard.md`, all parts. Part 6 gives the form of a job aid.
- `plans/archive/role-pilot/reference/decisions.md`, D-1, and `plans/archive/role-pilot/reference/role-matrix.md`: what this role may and may not do.
- `docs/job-aids/README.md`: the form of a walk file and how to run a walk.
- `docs/glossary.md`.
- `data/demo/README.md` and the files in `data/demo/portfolio/`: the applications of the demonstration. Each walk starts from a new copy of them.
- Start the product and do the tasks yourself first: `python3 scripts/dev.py los demo --db var/aid.sqlite3 --port 8010`, then open `/start`.

## Change

- Write the walk `docs/job-aids/walks/loan-officer.json` first. One task of the walk for each task of the job aid, in the same order, with the same acts. Store an image after the act that shows the result.
- Write `docs/job-aids/Job Aid-Loan Officer.md` in the form of the standard. The tasks:

  1. Start the product and choose your role.
  2. Read your open applications and their compliance marks.
  3. Take a new application for a consumer home loan: the party, the credit request, the collateral.
  4. Price the credit request, and read what the rules decided and why.
  5. Give the Loan Estimate, record the intent to proceed, then charge a fee. Show first what the product stops when the order is wrong.
  6. Order a valuation.
  7. Mark the application complete, so that the credit analyst gets it.
  8. Record a condition before closing.
  9. Find why a field is on a form: from the field to the requirement and the regulation.

- The main screens of this role, each with one image or more: the start page, the home page, the list of applications, the application page, the pricing form, the fees page, the valuation page, the page that says why a field exists.
- For each act that the product stops, say what the person sees, why (the rule in plain words and the citation that the screen shows) and what to do next.
- Write the part "What you cannot do in this role" from the role matrix, with the role that does each of those acts.
- Run the walk until it passes: `python3 scripts/dev.py run -- python tools/capture_screens.py --walk loan-officer`. The images come from the walk.
- **When the product is wrong.** If a task cannot be done because of a defect of the product, or a screen breaks the standard, do not change the product: it is outside `touches`. Write the finding in `plans/archive/role-pilot/records/walk-findings-loan-officer.md`: what you did, what you expected, what the product did, the address. Then end the task of the walk before the defect, and write in the job aid, under that task, one line "Known problem:" with a short text. Step `k01-walk-findings` repairs the product and removes the line.
- When you find no defect, the findings file holds the one line "No finding."

## Do not change

- The product, the portfolio and the tool. Files outside `touches`. The `gate` command.

## Done when

- The walk passes and makes each image that the job aid names.
- The job aid passes `python3 scripts/check_ste.py` and `python3 scripts/check_terms.py`.
- The gate passes.

## Record

2026-12-08. The gate passed: the walk `loan-officer` (20 images), `check_ste.py`, `check_terms.py`, the findings file and `check_context.py`. `python3 scripts/dev.py fmt` changed no file. `capture_screens.py --check` gave 0 problems.

Decisions for later steps:

- The job aid is `docs/job-aids/Job Aid-Loan Officer.md`. The findings are F1 to F6 in `plans/archive/role-pilot/records/walk-findings-loan-officer.md`.
- The walk takes a new application (A-2027-0028) for tasks 3, 4 and 6. It uses A-2027-0026 for tasks 5 and 7, and A-2027-0017 for tasks 8 and 9.
- Task 5 ends before the fee (F1). Task 3 leaves **Address** empty (F2). Task 8 only reads (F3).
- When `k01-walk-findings` repairs F2, task 5 can use the new application. Add the missing acts to the walk when the repairs are made.
- The step added no table and no operation.

## Resume notes

(none)

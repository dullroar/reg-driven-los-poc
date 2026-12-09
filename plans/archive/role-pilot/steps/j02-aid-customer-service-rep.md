---
id: j02-aid-customer-service-rep
status: done
depends_on: [g05-capture-tool, g04-demo-portfolio-compliance, t01-terms, d02-credit-report-screens, t09-entry-forms, t07-screens-compliance]
touches:
  - docs/job-aids/Job Aid-Customer Service Rep.md
  - docs/job-aids/walks/customer-service-rep.json
  - docs/job-aids/images/customer-service-rep
  - plans/archive/role-pilot/records/walk-findings-customer-service-rep.md
  - data/reference/system_tables.d/j02-aid-customer-service-rep.csv
  - tests/api/operation_roles.d/j02-aid-customer-service-rep.csv
lane: none
gate: python3 scripts/dev.py run -- python tools/capture_screens.py --walk customer-service-rep && python3 scripts/check_ste.py "docs/job-aids/Job Aid-Customer Service Rep.md" && python3 scripts/check_terms.py "docs/job-aids/Job Aid-Customer Service Rep.md" && test -s plans/archive/role-pilot/records/walk-findings-customer-service-rep.md && python3 scripts/check_context.py
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-08T12:39:51Z"
evidence: gate passed 2026-12-08 (driver-verified)
---
# Write the job aid of the Customer Service Rep, with its walk and its images

## Why

The owner wants a job aid for each job role, with one image or more for each main screen. The reader is a person who does this job at a lender and is not technical.

## The role

The customer service representative enters the loan data, makes the documents and calls the customer for missing items and supporting documents. The representative does not price a credit request and does not decide.

Sign in as Cora Sorrel (`u-csr`).

## Read first

- `plans/archive/role-pilot/reference/screen-standard.md`, all parts. Part 6 gives the form of a job aid.
- `plans/archive/role-pilot/reference/decisions.md`, D-1, and `plans/archive/role-pilot/reference/role-matrix.md`: what this role may and may not do.
- `docs/job-aids/README.md`: the form of a walk file and how to run a walk.
- `docs/glossary.md`.
- `data/demo/README.md` and the files in `data/demo/portfolio/`: the applications of the demonstration. Each walk starts from a new copy of them.
- Start the product and do the tasks yourself first: `python3 scripts/dev.py los demo --db var/aid.sqlite3 --port 8010`, then open `/start`.

## Change

- Write the walk `docs/job-aids/walks/customer-service-rep.json` first. One task of the walk for each task of the job aid, in the same order, with the same acts. Store an image after the act that shows the result.
- Write `docs/job-aids/Job Aid-Customer Service Rep.md` in the form of the standard. The tasks:

  1. Start the product and choose your role.
  2. Read the applications that wait for data or a notice.
  3. Enter a new application from a telephone call, and add a second party.
  4. Get a credit report from the demonstration bureau, and read the score.
  5. Record a supporting document and ask for a verification.
  6. Mark an application incomplete, list the missing items, and send the notice of incompleteness.
  7. Record that the missing items arrived.
  8. Preview and send a notice, and record its receipt.
  9. See what you cannot do: try to price a credit request.

- The main screens of this role, each with one image or more: the home page, the entry forms, the credit reports page, the notices page with a preview, the tasks page.
- For each act that the product stops, say what the person sees, why (the rule in plain words and the citation that the screen shows) and what to do next.
- Write the part "What you cannot do in this role" from the role matrix, with the role that does each of those acts.
- Run the walk until it passes: `python3 scripts/dev.py run -- python tools/capture_screens.py --walk customer-service-rep`. The images come from the walk.
- **When the product is wrong.** If a task cannot be done because of a defect of the product, or a screen breaks the standard, do not change the product: it is outside `touches`. Write the finding in `plans/archive/role-pilot/records/walk-findings-customer-service-rep.md`: what you did, what you expected, what the product did, the address. Then end the task of the walk before the defect, and write in the job aid, under that task, one line "Known problem:" with a short text. Step `k01-walk-findings` repairs the product and removes the line.
- When you find no defect, the findings file holds the one line "No finding."

## Do not change

- The product, the portfolio and the tool. Files outside `touches`. The `gate` command.

## Done when

- The walk passes and makes each image that the job aid names.
- The job aid passes `python3 scripts/check_ste.py` and `python3 scripts/check_terms.py`.
- The gate passes.

## Record

Date: 2026-12-08.

Command: the `gate` command of this step. Result: pass. The walk `customer-service-rep` made 17 images.

Decisions and facts that later steps need:

- `plans/archive/role-pilot/records/walk-findings-customer-service-rep.md` holds 10 findings for step `k01-walk-findings`.
- The job aid has five lines "Known problem:". They are for findings 1 to 5.
- Task 5 of the walk stops before the defect: no screen records a document. When the screen exists, add the acts and an image.
- The walk uses A-2027-0012, A-2027-0026, A-2027-0027 and the new application A-2027-0028.
- The walk selects each recipient by name, because the order of the recipient list changes.

## Resume notes

(none)

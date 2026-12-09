---
id: j05-aid-compliance-specialist
status: done
depends_on: [g05-capture-tool, g04-demo-portfolio-compliance, t01-terms, e04-reports-page, t07-screens-compliance, t08-screens-reports-admin]
touches:
  - docs/job-aids/Job Aid-Compliance Specialist.md
  - docs/job-aids/walks/compliance-specialist.json
  - docs/job-aids/images/compliance-specialist
  - plans/archive/role-pilot/records/walk-findings-compliance-specialist.md
  - data/reference/system_tables.d/j05-aid-compliance-specialist.csv
  - tests/api/operation_roles.d/j05-aid-compliance-specialist.csv
lane: none
gate: python3 scripts/dev.py run -- python tools/capture_screens.py --walk compliance-specialist && python3 scripts/check_ste.py "docs/job-aids/Job Aid-Compliance Specialist.md" && python3 scripts/check_terms.py "docs/job-aids/Job Aid-Compliance Specialist.md" && test -s plans/archive/role-pilot/records/walk-findings-compliance-specialist.md && python3 scripts/check_context.py
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-08T11:05:08Z"
evidence: gate passed 2026-12-08 (driver-verified)
---
# Write the job aid of the Compliance Specialist, with its walk and its images

## Why

The owner wants a job aid for each job role, with one image or more for each main screen. The reader is a person who does this job at a lender and is not technical.

## The role

The compliance specialist monitors the compliance of the lender: which applications are in and out of compliance in each regime, why, and what must happen. The specialist approves an override as the second user, keeps the HMDA register and makes the reports.

Sign in as Colette Compton (`u-comp`).

## Read first

- `plans/archive/role-pilot/reference/screen-standard.md`, all parts. Part 6 gives the form of a job aid.
- `plans/archive/role-pilot/reference/decisions.md`, D-1, and `plans/archive/role-pilot/reference/role-matrix.md`: what this role may and may not do.
- `docs/job-aids/README.md`: the form of a walk file and how to run a walk.
- `docs/glossary.md`.
- `data/demo/README.md` and the files in `data/demo/portfolio/`: the applications of the demonstration. Each walk starts from a new copy of them.
- Start the product and do the tasks yourself first: `python3 scripts/dev.py los demo --db var/aid.sqlite3 --port 8010`, then open `/start`.

## Change

- Write the walk `docs/job-aids/walks/compliance-specialist.json` first. One task of the walk for each task of the job aid, in the same order, with the same acts. Store an image after the act that shows the result.
- Write `docs/job-aids/Job Aid-Compliance Specialist.md` in the form of the standard. The tasks:

  1. Start the product and choose your role.
  2. Read the compliance dashboard: the four marks, the filters, the counts.
  3. Open an application that is out of compliance, read the reasons, and go to the rule, the facts and the citation.
  4. Open the compliance file of one application and print it.
  5. Approve or refuse an override that another user asked for.
  6. Record the monitoring information and read its access log.
  7. Keep the HMDA register: store the rows, document an exclusion, lock a quarter, get the file.
  8. Read the other reports: young, beginning and small farmers; overrides; the report to the board; retention.
  9. See how a change of a regulation enters the product: propose a new value of one parameter, and see that a second user must approve it.

- The main screens of this role, each with one image or more: the compliance dashboard, the compliance file, a determination with its lineage, the reports page, the HMDA register, the monitoring information.
- For each act that the product stops, say what the person sees, why (the rule in plain words and the citation that the screen shows) and what to do next.
- Write the part "What you cannot do in this role" from the role matrix, with the role that does each of those acts.
- Run the walk until it passes: `python3 scripts/dev.py run -- python tools/capture_screens.py --walk compliance-specialist`. The images come from the walk.
- **When the product is wrong.** If a task cannot be done because of a defect of the product, or a screen breaks the standard, do not change the product: it is outside `touches`. Write the finding in `plans/archive/role-pilot/records/walk-findings-compliance-specialist.md`: what you did, what you expected, what the product did, the address. Then end the task of the walk before the defect, and write in the job aid, under that task, one line "Known problem:" with a short text. Step `k01-walk-findings` repairs the product and removes the line.
- When you find no defect, the findings file holds the one line "No finding."

## Do not change

- The product, the portfolio and the tool. Files outside `touches`. The `gate` command.

## Done when

- The walk passes and makes each image that the job aid names.
- The job aid passes `python3 scripts/check_ste.py` and `python3 scripts/check_terms.py`.
- The gate passes.

## Record

2026-12-08. The gate command of this step passed. The walk passed and stored 22 images.
`python3 scripts/dev.py run -- python tools/capture_screens.py --check` gave 0 problems.

Decisions and facts for later steps:

- The findings are in `plans/archive/role-pilot/records/walk-findings-compliance-specialist.md` (11 items).
- The compliance file and the lineage have no image, because no screen has a link to them (finding 1).
- Only an Administrator may propose a parameter. Task 9 uses Adrian Aldridge and Ainsley Ashgrove for the two acts.
- The walk selects the party on the monitoring form, because the order of the parties changes (finding 6).

## Resume notes

(none)

---
id: j06-aid-examiner
status: done
depends_on: [g05-capture-tool, g04-demo-portfolio-compliance, t01-terms, e04-reports-page, t08-screens-reports-admin]
touches:
  - docs/job-aids/Job Aid-Examiner.md
  - docs/job-aids/walks/examiner.json
  - docs/job-aids/images/examiner
  - plans/archive/role-pilot/records/walk-findings-examiner.md
  - data/reference/system_tables.d/j06-aid-examiner.csv
  - tests/api/operation_roles.d/j06-aid-examiner.csv
lane: none
gate: python3 scripts/dev.py run -- python tools/capture_screens.py --walk examiner && python3 scripts/check_ste.py "docs/job-aids/Job Aid-Examiner.md" && python3 scripts/check_terms.py "docs/job-aids/Job Aid-Examiner.md" && test -s plans/archive/role-pilot/records/walk-findings-examiner.md && python3 scripts/check_context.py
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-08T11:08:25Z"
evidence: gate passed 2026-12-08 (driver-verified)
---
# Write the job aid of the Examiner, with its walk and its images

## Why

The owner wants a job aid for each job role, with one image or more for each main screen. The reader is a person who does this job at a lender and is not technical.

## The role

The examiner audits the lender. This role reads and changes nothing. The examiner chooses loans, reads the proof for each regime and follows each result back to the facts and the regulation.

Sign in as Ezra Elmwood (`u-exam`).

## Read first

- `plans/archive/role-pilot/reference/screen-standard.md`, all parts. Part 6 gives the form of a job aid.
- `plans/archive/role-pilot/reference/decisions.md`, D-1, and `plans/archive/role-pilot/reference/role-matrix.md`: what this role may and may not do.
- `docs/job-aids/README.md`: the form of a walk file and how to run a walk.
- `docs/glossary.md`.
- `data/demo/README.md` and the files in `data/demo/portfolio/`: the applications of the demonstration. Each walk starts from a new copy of them.
- Start the product and do the tasks yourself first: `python3 scripts/dev.py los demo --db var/aid.sqlite3 --port 8010`, then open `/start`.

## Change

- Write the walk `docs/job-aids/walks/examiner.json` first. One task of the walk for each task of the job aid, in the same order, with the same acts. Store an image after the act that shows the result.
- Write `docs/job-aids/Job Aid-Examiner.md` in the form of the standard. The tasks:

  1. Start the product and choose your role.
  2. Read the compliance dashboard, and choose a sample: one booked loan, one denied application, one application that is out of compliance.
  3. Open the compliance file of the booked loan: for each regime, the determination, the deadlines, the notices that went out.
  4. Follow one determination back: the facts that the rule read, their sources, the parameters, then the requirement and the regulation text.
  5. Read the denied application: the reasons, the notice of action, the dates.
  6. Read the controls: who decided under which delegated authority, the overrides and exceptions, the separation of duties.
  7. Read the access log of the monitoring information. This role does not see the values.
  8. See that this role changes nothing: an act is not on the screen.

- The main screens of this role, each with one image or more: the compliance dashboard, the compliance file, the lineage page, the trace page of one requirement, the access log.
- For each act that the product stops, say what the person sees, why (the rule in plain words and the citation that the screen shows) and what to do next.
- Write the part "What you cannot do in this role" from the role matrix, with the role that does each of those acts.
- Run the walk until it passes: `python3 scripts/dev.py run -- python tools/capture_screens.py --walk examiner`. The images come from the walk.
- **When the product is wrong.** If a task cannot be done because of a defect of the product, or a screen breaks the standard, do not change the product: it is outside `touches`. Write the finding in `plans/archive/role-pilot/records/walk-findings-examiner.md`: what you did, what you expected, what the product did, the address. Then end the task of the walk before the defect, and write in the job aid, under that task, one line "Known problem:" with a short text. Step `k01-walk-findings` repairs the product and removes the line.
- When you find no defect, the findings file holds the one line "No finding."

## Do not change

- The product, the portfolio and the tool. Files outside `touches`. The `gate` command.

## Done when

- The walk passes and makes each image that the job aid names.
- The job aid passes `python3 scripts/check_ste.py` and `python3 scripts/check_terms.py`.
- The gate passes.

## Record

(none yet)

## Resume notes

(none)

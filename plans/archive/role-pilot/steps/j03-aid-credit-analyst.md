---
id: j03-aid-credit-analyst
status: done
depends_on: [g05-capture-tool, g04-demo-portfolio-compliance, t01-terms, d05-decision-screen-scored, t04-screens-applications]
touches:
  - docs/job-aids/Job Aid-Credit Analyst.md
  - docs/job-aids/walks/credit-analyst.json
  - docs/job-aids/images/credit-analyst
  - plans/archive/role-pilot/records/walk-findings-credit-analyst.md
  - data/reference/system_tables.d/j03-aid-credit-analyst.csv
  - tests/api/operation_roles.d/j03-aid-credit-analyst.csv
lane: none
gate: python3 scripts/dev.py run -- python tools/capture_screens.py --walk credit-analyst && python3 scripts/check_ste.py "docs/job-aids/Job Aid-Credit Analyst.md" && python3 scripts/check_terms.py "docs/job-aids/Job Aid-Credit Analyst.md" && test -s plans/archive/role-pilot/records/walk-findings-credit-analyst.md && python3 scripts/check_context.py
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-08T10:13:29Z"
evidence: gate passed 2026-12-08 (driver-verified)
---
# Write the job aid of the Credit Analyst, with its walk and its images

## Why

The owner wants a job aid for each job role, with one image or more for each main screen. The reader is a person who does this job at a lender and is not technical.

## The role

The credit analyst analyses a credit request that is not scored, writes the credit narrative and recommends or records the decision in the limits of the delegated authority. For a scored credit request, the analyst reads the recommendation of the scorecard.

Sign in as Ulysses Underhill (`u-uw1`).

## Read first

- `plans/archive/role-pilot/reference/screen-standard.md`, all parts. Part 6 gives the form of a job aid.
- `plans/archive/role-pilot/reference/decisions.md`, D-1, and `plans/archive/role-pilot/reference/role-matrix.md`: what this role may and may not do.
- `docs/job-aids/README.md`: the form of a walk file and how to run a walk.
- `docs/glossary.md`.
- `data/demo/README.md` and the files in `data/demo/portfolio/`: the applications of the demonstration. Each walk starts from a new copy of them.
- Start the product and do the tasks yourself first: `python3 scripts/dev.py los demo --db var/aid.sqlite3 --port 8010`, then open `/start`.

## Change

- Write the walk `docs/job-aids/walks/credit-analyst.json` first. One task of the walk for each task of the job aid, in the same order, with the same acts. Store an image after the act that shows the result.
- Write `docs/job-aids/Job Aid-Credit Analyst.md` in the form of the standard. The tasks:

  1. Start the product and choose your role.
  2. Read the applications to analyse.
  3. Open a scored credit request: read the score, the recommendation and its reason, and decide as the scorecard recommends.
  4. Open a credit request that is not scored: record the results of the underwriting standards, add an exception, choose the valuation to rely on, and write the credit narrative.
  5. Record a decision, and see what the check before the decision stops and why.
  6. Deny a credit request with specific reasons, and see the content of the notice of action.
  7. See the limit of your authority: a decision over the limit goes to an approver.

- The main screens of this role, each with one image or more: the home page, the decision screen with the scorecard, the underwriting standards, the credit narrative, the valuation page, the determinations of an application.
- For each act that the product stops, say what the person sees, why (the rule in plain words and the citation that the screen shows) and what to do next.
- Write the part "What you cannot do in this role" from the role matrix, with the role that does each of those acts.
- Run the walk until it passes: `python3 scripts/dev.py run -- python tools/capture_screens.py --walk credit-analyst`. The images come from the walk.
- **When the product is wrong.** If a task cannot be done because of a defect of the product, or a screen breaks the standard, do not change the product: it is outside `touches`. Write the finding in `plans/archive/role-pilot/records/walk-findings-credit-analyst.md`: what you did, what you expected, what the product did, the address. Then end the task of the walk before the defect, and write in the job aid, under that task, one line "Known problem:" with a short text. Step `k01-walk-findings` repairs the product and removes the line.
- When you find no defect, the findings file holds the one line "No finding."

## Do not change

- The product, the portfolio and the tool. Files outside `touches`. The `gate` command.

## Done when

- The walk passes and makes each image that the job aid names.
- The job aid passes `python3 scripts/check_ste.py` and `python3 scripts/check_terms.py`.
- The gate passes.

## Record

Date of the work: 2026-12-08.

Command: the `gate` command of this step. Result: pass. The walk `credit-analyst` passed and stored 14 images. `check_ste.py` and `check_terms.py` found 0 problems. `check_context.py` passed. `capture_screens.py --check` found 0 problems.

Decisions that later steps need:

- The findings are in `plans/archive/role-pilot/records/walk-findings-credit-analyst.md`. Step `k01-walk-findings` must read them.
- The job aid has four lines "Known problem:": no screen for the measured values of the standards; the choice of a valuation counts as its order; no scored credit request can be decided; grades 6 to 8 show "Not recorded".
- The walk expects the refusals that these defects cause (tasks "Read a scored credit request" and "Record a decision"). A repair must change the walk and the job aid.
- The step added no table and no operation. Thus it made no file in `system_tables.d` or `operation_roles.d`.

## Resume notes

(none)

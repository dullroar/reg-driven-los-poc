---
id: j04-aid-appraiser
status: done
depends_on: [g05-capture-tool, g04-demo-portfolio-compliance, t01-terms, c07-appraiser-desk]
touches:
  - docs/job-aids/Job Aid-Appraiser.md
  - docs/job-aids/walks/appraiser.json
  - docs/job-aids/images/appraiser
  - plans/archive/role-pilot/records/walk-findings-appraiser.md
  - data/reference/system_tables.d/j04-aid-appraiser.csv
  - tests/api/operation_roles.d/j04-aid-appraiser.csv
lane: none
gate: python3 scripts/dev.py run -- python tools/capture_screens.py --walk appraiser && python3 scripts/check_ste.py "docs/job-aids/Job Aid-Appraiser.md" && python3 scripts/check_terms.py "docs/job-aids/Job Aid-Appraiser.md" && test -s plans/archive/role-pilot/records/walk-findings-appraiser.md && python3 scripts/check_context.py
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-08T10:12:24Z"
evidence: gate passed 2026-12-08 (driver-verified)
---
# Write the job aid of the Appraiser, with its walk and its images

## Why

The owner wants a job aid for each job role, with one image or more for each main screen. The reader is a person who does this job at a lender and is not technical.

## The role

The appraiser values the property that secures a loan. The appraiser is independent of the credit decision: this role does not see the amount of the credit, the pricing or the decision.

Sign in as Vera Valmont (`u-appraiser`).

## Read first

- `plans/archive/role-pilot/reference/screen-standard.md`, all parts. Part 6 gives the form of a job aid.
- `plans/archive/role-pilot/reference/decisions.md`, D-1, and `plans/archive/role-pilot/reference/role-matrix.md`: what this role may and may not do.
- `docs/job-aids/README.md`: the form of a walk file and how to run a walk.
- `docs/glossary.md`.
- `data/demo/README.md` and the files in `data/demo/portfolio/`: the applications of the demonstration. Each walk starts from a new copy of them.
- Start the product and do the tasks yourself first: `python3 scripts/dev.py los demo --db var/aid.sqlite3 --port 8010`, then open `/start`.

## Change

- Write the walk `docs/job-aids/walks/appraiser.json` first. One task of the walk for each task of the job aid, in the same order, with the same acts. Store an image after the act that shows the result.
- Write `docs/job-aids/Job Aid-Appraiser.md` in the form of the standard. The tasks:

  1. Start the product and choose your role.
  2. Read the valuations to complete.
  3. Open one order: the property, the address, what is asked.
  4. Record the result: the value, the basis, the approaches, the inspection, your credential.
  5. Confirm your independence and that no target value was given. Show first what the product stops when a confirmation is missing.
  6. See the completed valuation in your list.
  7. See what you cannot do: the credit request is not open to this role.

- The main screens of this role, each with one image or more: the home page, the appraiser desk, the order page, the result form.
- For each act that the product stops, say what the person sees, why (the rule in plain words and the citation that the screen shows) and what to do next.
- Write the part "What you cannot do in this role" from the role matrix, with the role that does each of those acts.
- Run the walk until it passes: `python3 scripts/dev.py run -- python tools/capture_screens.py --walk appraiser`. The images come from the walk.
- **When the product is wrong.** If a task cannot be done because of a defect of the product, or a screen breaks the standard, do not change the product: it is outside `touches`. Write the finding in `plans/archive/role-pilot/records/walk-findings-appraiser.md`: what you did, what you expected, what the product did, the address. Then end the task of the walk before the defect, and write in the job aid, under that task, one line "Known problem:" with a short text. Step `k01-walk-findings` repairs the product and removes the line.
- When you find no defect, the findings file holds the one line "No finding."

## Do not change

- The product, the portfolio and the tool. Files outside `touches`. The `gate` command.

## Done when

- The walk passes and makes each image that the job aid names.
- The job aid passes `python3 scripts/check_ste.py` and `python3 scripts/check_terms.py`.
- The gate passes.

## Record

2026-12-08. The gate command of this step passes: the walk `appraiser` passes and stores 9 images; `check_ste.py` and `check_terms.py` give 0 problems; `check_context.py` passes.

- The findings file has four findings (F1 to F4). No finding stops a task. Step `k01-walk-findings` repairs them and removes the "Known problem:" lines.
- The title of task 4 is "Record the value and your credential", because the check of terms refuses the word "result" in a title.
- The walk cannot open an address that answers 403. Thus no image shows the refusal of an application address. A one-time check with a test client gave 403 and the text "Your role does not allow this page." for `/applications`.
- The step added no table and no operation. Thus the two `.d` files in `touches` do not exist.

## Resume notes

(none)

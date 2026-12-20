---
id: 04-page
status: done
depends_on: [03-rerun-walks]
touches:
  - SAMPLE_LOAN.md
  - README.md
  - GETTING_STARTED.md
  - docs/README.md
  - docs/demo-script.md
  - tests/web/test_sample_loan_page.py
  - plans/sample-loan
lane: none
gate: python3 scripts/dev.py test tests/web/test_sample_loan_page.py && python3 scripts/check_ste.py SAMPLE_LOAN.md && python3 scripts/check_docs.py reader && python3 scripts/check_context.py
claimed_by: ""
claimed_at: ""
evidence: "2026-12-19: tests/web/test_sample_loan_page.py: 6 passed. check_ste.py SAMPLE_LOAN.md: 0 problems. check_context.py: each check ok. check_docs.py reader: see the Result."
---

# Write the root page SAMPLE_LOAN.md

## Read first

- `plans/sample-loan/reference/design.md`: the facts, the differences and the narrative link.
- The records of steps `01-portfolio` and `02-walk`: the state of the loan and the list of images.

## Change

- `SAMPLE_LOAN.md` in the root. It is for a person who gives or reads a demonstration. It has these parts:
  1. What the sample loan is, in three sentences. All data is fictional. Nothing is legal advice.
  2. The facts of the loan, as a table.
  3. The link to the narrative in the Compliance repository, and what the narrative holds.
  4. Where the loan is in its work on the demonstration date, as a short list of dated events.
  5. How to open the loan: with Docker (`docs/run-with-docker.md`) and with `uv run los demo`. The number is `A-2026-0002`.
  6. The loan in each job role: one heading for each role, one or two sentences, and the images of that role. Link each role to its job aid.
  7. What differs from the narrative, and why (dates, place, stage, rate tables).
  8. How to change the loan: the portfolio file, the walk, and the commands that make the images again.
- Name each image as `docs/job-aids/images/sample-loan/<nn>-<name>.png`. Name each image of the walk.
- `tests/web/test_sample_loan_page.py`: a new test. Each image link of `SAMPLE_LOAN.md` is a file. Each image of the walk `sample-loan` is in the page. The page links to the narrative address of the design file. The page holds the application number and the amount.
- `README.md`, `GETTING_STARTED.md` and `docs/README.md`: one line each that links to the page.
- `docs/demo-script.md`: one row for `A-2026-0002` in the table of applications.

## Do not change

- Files outside `touches`. The `gate` command. Do not link to a path in `plans/`: `check_docs.py` refuses it.

## Already done by earlier steps

- `02-walk`: the images in `docs/job-aids/images/sample-loan/`.

## Done when

- The gate passes.

## Record

Set `status: done`. Fill `evidence` with the gate command, the result and the date.

## Result

- `SAMPLE_LOAN.md` shows the 19 images of the walk `sample-loan` below eight job roles.
- The page links to the narrative and to the page `SAMPLE_LOAN.md` of the Compliance repository. The second link works only after the Compliance branch `plan/sample-loan` is on `master` there.
- The images stay in `docs/job-aids/images/sample-loan/` and not in a folder `assets/`: the tool owns that folder, `capture_screens.py --check` proves it, and the help pages of the product serve it.
- On Windows, `check_docs.py reader` reports that `docs/traceability.md` differs from `scripts/trace.py matrix`. Step `06-acceptance` runs the check on Linux.

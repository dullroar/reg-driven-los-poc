---
id: 02-walk
status: pending
depends_on: [01-portfolio]
touches:
  - docs/job-aids/walks/sample-loan.json
  - docs/job-aids/images/sample-loan
  - docs/job-aids/Job Aid-*.md
  - docs/job-aids/README.md
  - tests/web/test_walk_links.py
  - tests/tools/test_capture_screens.py
  - plans/sample-loan
lane: browser
gate: python3 scripts/dev.py run -- python tools/capture_screens.py --walk sample-loan && python3 scripts/dev.py run -- python tools/capture_screens.py --check && python3 scripts/check_ste.py --max-problems 8 docs/job-aids && python3 scripts/check_terms.py docs/job-aids docs/glossary.md src/los/web/templates && python3 scripts/dev.py test tests/web/test_walk_links.py tests/tools/test_capture_screens.py
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Make the walk of the sample loan and show the loan in each job aid

## Read first

- `docs/job-aids/README.md`: the form of a walk and the rules of the check.
- `plans/sample-loan/reference/design.md`, the table "What each role shows".
- The record of step `01-portfolio`: the state of the application.
- `plans/archive/role-pilot/reference/screen-standard.md`, part 6: the standard for a job aid.

## Change

- `docs/job-aids/walks/sample-loan.json`: one task for each job role. Each task starts as the user of that role, opens application `A-2026-0002`, goes to the main screens of that role and stores one to three images. The walk reads. It changes no data, so that it can run on a demonstration that a person uses.
- `docs/job-aids/images/sample-loan/`: the tool makes the images. Do not make an image by hand.
- Each `docs/job-aids/Job Aid-*.md`: add one part, "See the sample loan", before the last part of the job aid. It says what the sample loan is, gives the steps of the task of that role in the walk, and names the images of that role. The file `Job Aid-Other Roles.md` gets the tasks of the approver and the closer.
- Each image of the walk must be in one job aid. The check fails for an image that no job aid names.
- `docs/job-aids/README.md`: add one paragraph on the walk `sample-loan`.

## Do not change

- Files outside `touches`. The `gate` command. The tool `tools/capture_screens.py`.
- An existing task of a job aid, or the walk of a job aid.

## Already done by earlier steps

- `01-portfolio`: a new demonstration has application `A-2026-0002`.

## Done when

- The gate passes. The walk makes 12 images or more, with one or more for each of the eight roles of the design table.

## Record

Set `status: done`. Fill `evidence` with the gate command, the result and the date. List the names of the images and the role of each one below this line. Step `04-page` and the Compliance repository use the list.

## Resume notes

(none)

---
id: 03-rerun-walks
status: pending
depends_on: [02-walk]
touches:
  - docs/job-aids/walks
  - docs/job-aids/images
  - docs/job-aids/Job Aid-*.md
  - docs/demo-script.md
  - plans/sample-loan
lane: browser
gate: python3 scripts/dev.py run -- python tools/capture_screens.py --all && python3 scripts/dev.py run -- python tools/capture_screens.py --check && python3 scripts/check_ste.py docs/job-aids && python3 scripts/dev.py test tests/web/test_walk_links.py tests/browser
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Run each walk again with the new portfolio and repair what is no longer true

The sample loan is a new row in the lists, the dashboards and the appraiser desk. An image of an old walk can show a list with no sample loan. A walk can fail, because it counts rows or takes the first row.

## Change

- Run `python3 scripts/dev.py run -- python tools/capture_screens.py --all`. It takes 20 minutes or more.
- For a walk that fails, read the image of the failure. If the walk or the job aid is no longer true, correct the two of them in the smallest way. For example, add `within` to an action, or change a count in the text of the job aid.
- If the product is wrong, do not hide the defect in the walk. Write it under "Resume notes" and set `status: blocked`.
- Commit the images that changed. An image that did not change stays as it is.
- `docs/demo-script.md`: correct a count or a row that the new application changed. Add no new stop.

## Do not change

- Files outside `touches`. The `gate` command. The walk `sample-loan` and its images, but when the run makes the same images again.
- The portfolio files. If a portfolio file must change, stop and write the reason under "Resume notes".

## Already done by earlier steps

- `01-portfolio`: the application `A-2026-0002`. `02-walk`: the walk `sample-loan`.

## Done when

- The gate passes: each walk passes in a browser, and the check finds no problem.

## Record

Set `status: done`. Fill `evidence` with the gate command, the result and the date. List each walk or job aid that you changed, and why.

## Resume notes

(none)

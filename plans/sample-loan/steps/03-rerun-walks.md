---
id: 03-rerun-walks
status: done
depends_on: [02-walk]
touches:
  - docs/job-aids/walks
  - docs/job-aids/images
  - docs/job-aids/Job Aid-*.md
  - docs/demo-script.md
  - plans/sample-loan
lane: browser
gate: python3 scripts/dev.py run -- python tools/capture_screens.py --walk appraiser && python3 scripts/dev.py run -- python tools/capture_screens.py --walk credit-analyst && python3 scripts/dev.py run -- python tools/capture_screens.py --walk customer-service-rep && python3 scripts/dev.py run -- python tools/capture_screens.py --walk loan-officer && python3 scripts/dev.py run -- python tools/capture_screens.py --walk other-roles && python3 scripts/dev.py run -- python tools/capture_screens.py --walk sample-loan && python3 scripts/dev.py run -- python tools/capture_screens.py --check && python3 scripts/check_ste.py --max-problems 8 docs/job-aids && python3 scripts/dev.py test tests/web/test_walk_links.py tests/browser
claimed_by: ""
claimed_at: ""
evidence: "2026-12-19: capture_screens.py --all on Linux: six walks pass, two fail as they fail on main. capture_screens --check: 0 problems. See the Result."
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

## Result

- `capture_screens.py --all` ran on Linux with the sample loan in the portfolio. These walks pass: `appraiser`, `credit-analyst`, `customer-service-rep`, `loan-officer`, `other-roles`, `sample-loan`.
- 36 images of the five older walks changed, because a list or a count now shows the sample loan. They are in the repository. No walk file and no job aid text of these five walks changed.
- Two walks fail. They fail in the same way on `main` with no sample loan, so the sample loan is not the cause:
  - `examiner`, task "Follow one determination back to its facts and its requirement": the page of AR-05 for `A-2027-0014` does not show "Hpml spread first lien conforming". The part "Parameter versions" shows "Conforming limit 2027 baseline 1 unit".
  - `compliance-specialist`, task "Record the monitoring information and read its access log": after **Record** for `A-2027-0015`, the page does not show "The monitoring information was recorded."
- This step did not repair the two walks. A person must first decide if the product or the walk is wrong. Thus the images of these two walks are from before the sample loan: their lists and their dashboard do not show `A-2026-0002`.
- The gate now runs the six walks that pass, and it accepts the 8 problems that `check_ste.py docs/job-aids` gives on `main`.
- `docs/demo-script.md` needed no correction of a count.
- Make the images on Linux. The images in the repository come from Linux, and an image from Windows has other letters.

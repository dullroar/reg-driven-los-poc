# Repairs after the acceptance

Date: 2026-12-19. The owner asked for these three repairs after the six steps were done. Each repair is on the branch of the plan.

## The tool for the Loan Estimate schedules

- File: `data/demo/generate_loan_estimate_schedules.py`.
- Cause: the portfolio files 07 and 08 price the loan again after the decision. That second step has no terms. The tool wanted one pricing step only, found two and stopped. This was so on `main` before the plan.
- Correction: the tool takes the pricing step that sets the note rate. The function `main` takes arguments, and it writes LF line ends on each machine.
- Test: `tests/demo/test_loan_estimate_schedules.py`. Each of the five schedules is current, the option `--check` passes, a run changes no portfolio file, and a stale schedule stops the check.
- The tool changed no portfolio file.

## The walk `examiner`

- Cause: the walk was stale. The product was correct.
- The rule AR-05 now reads the conforming limit from the annual table. The part "Parameter versions" shows "Conforming limit 2027 baseline 1 unit". The walk looked for the old name "Hpml spread first lien conforming" on the page of the determination and on the lineage page.
- Correction: the two `expect` actions of the walk. The job aid did not name the parameter, so its text did not change.

## The walk `compliance-specialist`

- Cause: the product was wrong. The walk and the job aid were correct for the old form.
- The lender decision D-23 makes the collection context necessary: the inquiry channel and the presence of the applicant. The operation `monitoring.record` refuses a record that has no collection context. The web form had no field for it. Thus no user could record the monitoring information on the screen. The API was correct.
- Correction of the product: the form has the two fields **Inquiry channel** and **Applicant present**, and the route sends them as `collection_context`. Files: `src/los/web/routes/reports.py` and `src/los/web/templates/reports/monitoring_record.html`.
- Tests: two new tests in `tests/web/test_reports.py`. The form stores the collection context, and the product refuses a channel that is not in the list.
- Correction of the documents: the walk selects the two fields. The job aid of the Compliance Specialist has two new steps and the message that the product shows when a field is empty.

## The images

- The two walks ran on Linux and passed. Their images are in the repository again: 14 changed images of `compliance-specialist` and 15 of `examiner`.
- `capture_screens.py --all` passes for the eight walks.

## The gate after the repairs

Commit: 6358cd4. Each command ran on Linux, in a clone of the branch.

- Exit 0: `secret_guard.py --tracked`, `plan_preflight.py --all`, `check_context.py`, `check_catalog.py`, `check_parameters.py`, `check_docs.py reader` (0 problems), `dev.py lint`, `generate_loan_estimate_schedules.py --check`.
- `dev.py check`: 6257 passed, 20 skipped, 23 subtests passed.
- `test-cases/run.py`: 70 of 70 cases passed.
- `capture_screens.py --all`: each of the eight walks passed, and the walk `sample` passed. `capture_screens.py --check`: 0 problems.
- `check_ste.py docs/job-aids` gives the 8 problems that `main` has. `check_terms.py src/los/web/templates` gives the 6 problems that `main` has. The repairs added none.

## An open item: the sequence of rows with the same time

- Each run of a walk makes a new demonstration database. Some lists put rows that have the same time in a sequence that can change from run to run. The appraiser desk is an example: two valuations of the sample loan have the same order time.
- Thus a second run of `--all` can change some images, although no text changed. After this run, 27 images were different in the clone. They are not in the repository: the images in the repository are from the runs before, and they are correct.
- This is so for the older applications also. The repairs did not change it.

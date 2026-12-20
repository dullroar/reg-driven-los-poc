---
gist: "Read me when: you add, change or continue the sample loan (John and Mary Smith, application A-2026-0002), its walk, its images or the page SAMPLE_LOAN.md."
---

# Plan: sample-loan

This file is the high-level plan. The detail is in `steps/`. The facts and the decisions are in [reference/design.md](./reference/design.md).

## Approach

The sample loan of the Compliance repository becomes one file of the demonstration portfolio: `data/demo/portfolio/20-sample-loan.json`. A portfolio file is a list of operation calls, so the loan gets its records the same way as a loan that people enter. `los demo` runs the portfolio in the Docker image too. Thus one file puts the loan in each environment.

The application is received on 2026-12-30. The product then gives it the number `A-2026-0002`, and no number of 2027 changes (decision D-1).

One walk (`sample-loan`) opens the loan as each job role and stores the images. The job aids and the root page `SAMPLE_LOAN.md` name these images. The existing check of the tool then proves that each image has a walk and a reader.

The new application changes lists and counts that the other walks show. One step runs each walk again and repairs a walk or a job aid that is no longer true.

The plan changes data, documents and tests only. It changes no rule, no operation and no screen.

## Steps

| Step | Goal | Depends on |
| --- | --- | --- |
| 01-portfolio | The portfolio file of the sample loan, with its test. The other tests of the portfolio still pass. | none |
| 02-walk | The walk `sample-loan`, its images, and a part in each job aid that shows the loan. | 01-portfolio |
| 03-rerun-walks | Each other walk passes with the new portfolio. Its images are current. | 02-walk |
| 04-page | The root page `SAMPLE_LOAN.md` and the links to it. | 03-rerun-walks |
| 05-docker | A record that a container of `Dockerfile.demo` serves the sample loan. | 01-portfolio |
| 06-acceptance | The full checks pass on the plan head. | 04-page, 05-docker |

## Parallelism

The steps run one at a time (`jobs: 1`). Each walk starts its own server and browser, and the timing of a walk is sensitive to load. Steps 03 and 04 both change `docs/demo-script.md`, so step 04 comes after step 03. Step 05 needs Docker on the computer. It is a script step with an operator fallback.

## Test schedule

- Each step gate proves the change of that step with focused tests.
- Step 01 changes the data that many tests read. Its gate runs the tests of `tests/demo`, `tests/controls` and `tests/test_demo_command.py`. It owes the full level (`test_level: full`), because the portfolio is a shared fixture.
- Step 06 runs the full level of [the repository declaration](../../../test-levels.toml) on the frozen plan head.
- Hosted CI on the pull request stays the release gate.

## Risks

- **The rules do not accept a consumer file on a farm property.** Decision D-5 gives the fallback. Record the result in step 01.
- **A legal deadline of the new application is late on the demonstration date.** `tests/demo/test_compliance_marks.py` checks this. Change the times of the file, not the test.
- **The daily job of file 11 reads each application.** A deadline that is late becomes `missed`. Keep each deadline of the sample loan met or in the future.
- **A walk counts rows or takes "the first row".** The new application can change that row. Step 03 finds and repairs each case.
- **The browser of the walks is not installed.** Run `python3 scripts/dev.py run -- playwright install chromium` one time.
- **Docker does not run on the computer.** Step 05 then waits for the operator. The other steps do not need Docker.

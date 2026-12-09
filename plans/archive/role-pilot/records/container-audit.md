# Container audit (step `v03-container-audit`)

done-on: 2026-12-08
open-defects: 0

Done by the orchestrator session, with agents that it started. The image was built three times, each from a clean clone of `plan/role-pilot`.

## Image

| Pass | Commit | Size | Walks against the container |
| --- | --- | --- | --- |
| 1 | 9cf8297 | 412 MB | 4 of 8 passed |
| 2 | ed73c1a (after `r01-container-files`) | 414 MB | 8 of 8 passed |
| 3 | dfe1699 (after `r02`, `r03`, `r04`) | 415 MB | 8 of 8 passed |

## Results of each act

1. Clean copy: `git clone --branch plan/role-pilot` into a new folder, for each pass.
2. Build: `docker build -f Dockerfile.demo -t los-demo:audit .` passed each time.
3. Run as a tester: `LOS_DEMO_IMAGE=los-demo:audit launch/start-los-demo.sh` opened the start page with no other command. `docker port los-demo` gives `127.0.0.1:8000` only. The container runs as the user `los` (uid 10001), not root. The health check is `healthy`.
4. Walks against the container (`tools/capture_screens.py --walk <name> --url http://localhost:8000`, a reset before each walk): sample, loan-officer, customer-service-rep, credit-analyst, appraiser, compliance-specialist, examiner and other-roles pass (pass 3).
5. Restart: after a stop and a start, the demonstration date that a walk moved (2027-03-04) and a signed-in session stayed. The reset launcher gave new data (2027-03-03) and ended the session.
6. New eyes: seven agents, each with one container (ports 8001 to 8007), the job aid, its images and the glossary, and nothing else of the plan. Each followed the job aid in a browser as a person in the role. Each task of each job aid could be done.
7. Sort: see the defects and the ideas below.

## Defects and the step that repaired each

| Defect | Found by | Repaired by |
| --- | --- | --- |
| The image had no `scripts/trace.py` and no `tests/`: rule titles "Not found", the trace page gave 404, the health check still said `healthy` | Walks against the container (pass 1) | `r01-container-files` |
| Raw machine text of missing facts; code values in place of labels; `snake_case` and IDs as text; a technical error on the notice preview; a duplicate reason; the token "ok"; "Reasons confirmed by" on approvals; "No application" for a zero count; a broken glossary link on the help pages | New eyes | `r02-screen-text` |
| The overrides report showed the date of the determination, not of the request; the report to the board had no exceptions and no compensating controls | New eyes | `r02-screen-text` |
| A parameter change could not record its source (specification 1.2) | New eyes | `r02-screen-text` |
| Job aid steps that did not match the screens (change of user in Other Roles, the path of the Administrator, the link Credit report, the conditions task, the receipt of the Loan Estimate, Preview for the Examiner, the missing fact for the Credit Analyst) | New eyes | `r03-glossary-and-aids` |
| Words and abbreviations on the screens that the glossary did not hold | New eyes | `r04-glossary-terms` |

## Ideas for the owner (not built)

- Rule and gate trace pages show Python source and tests to business users; give business roles plain rule text with citations first, code in a fold.
- Open tasks in plain words with a link to the field to fill, and who can do each task.
- Hide buttons and forms a role cannot use (Record the value, Request an override, Compensating control unless the two-duties rule fired).
- List charged fees, recorded documents and verification requests, insurance policies and the booked classification on the application.
- Stop screens give the next step in plain words (for example "Ask the Loan Officer to order the valuation"); the authority stop names the limit exceeded.
- "Ask the Loan Officer" / create-a-task action next to missing facts and gates.
- A "Change user" link in the top bar.
- First dropdown choice "Choose" instead of "Not recorded"; date cells "No date set" instead of "Not recorded".
- Show "Relied on" as a state; disable the button once relied on.
- Pick-lists for coverage type, CECL segment, Call Report category; pricing form shows only the fields of the chosen rate type.
- Confirmation before locking the HMDA register or documenting an exclusion; list documented exclusions.
- Sort the applications list by number; collapse repeated "Determinations changed" event rows; show the dashboard count once.
- The daily job summary names the applications behind "Missed legal deadlines".
- Show the party's contact data to the CSR; show the current notice recipient after recording it.
- Appraiser home table shows the application number and principal applicant (owner kept this on 2026-12-07).

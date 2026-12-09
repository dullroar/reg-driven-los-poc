---
id: v03-container-audit
status: done
depends_on: [v02-sync-and-walk, r01-container-files, r02-screen-text, r03-glossary-and-aids, r04-glossary-terms]
touches:
  - plans/archive/role-pilot/records/container-audit.md
lane: none
gate: test -s plans/archive/role-pilot/records/container-audit.md && grep -q "^done-on:.20" plans/archive/role-pilot/records/container-audit.md && grep -q "^open-defects:.0" plans/archive/role-pilot/records/container-audit.md
agent: operator
claimed_by: operator
claimed_at: "2026-12-09T00:07:31Z"
evidence: gate passed 2026-12-09 (operator step, driver-verified)
---
# Orchestrator: build and run the container, and follow each job aid with new eyes

## Why an operator

A loop agent cannot run `docker`. The gate of a step proves what the step was told to prove. An audit by a reader with no history of the plan finds what the gates did not ask. The orchestrator session does this step. It can give the parts to agents that it starts from the session.

## What the orchestrator does

1. **Clean copy.** Clone the plan branch into a new folder. Use that folder for each next act.
2. **Build.** `docker build -f Dockerfile.demo -t los-demo:audit .` Record the size of the image.
3. **Run as a tester.** Set `LOS_DEMO_IMAGE=los-demo:audit` and run the launcher `launch/start-los-demo.sh`. The start page must open with no other command. Check that the port is bound to `127.0.0.1` only (`docker port los-demo`), that the container runs as a user that is not root, and that the health check is `healthy`.
4. **Walk against the container.** `python3 scripts/dev.py run -- python tools/capture_screens.py --all --url http://localhost:8000`. Reset the container between the walks that change data (`launch/` has the reset launcher).
5. **Restart.** Stop and start the container. The work of step 4 is still there, and the session is still signed in. Then run the reset launcher: the data is new again.
6. **New eyes.** For each of the seven job aids, start an agent that gets the job aid and the address of the product, and nothing else of this plan. It follows the job aid in a browser as a person in that job, and reports: each step that it could not do as written; each word that the glossary does not explain; each screen that shows a code, an ID or a technical error; each place where it did not know what to do next.
7. **Sort the reports.** A defect of the product or of a job aid gets a repair step in this plan (a new step file with its own `touches` and gate, before this step), and the walks run again. A wish for a new function goes to the record as an idea for the owner. It is not built.
8. Write `plans/archive/role-pilot/records/container-audit.md`: a line `done-on: <date>`, a line `open-defects: <count>`, the image size, the result of each act above, the defects with the step that repaired each one, and the ideas. Do not write a personal name.

## Done when

- The record exists, and it says `open-defects: 0`.

## Record

2026-12-08, orchestrator: the record is `plans/archive/role-pilot/records/container-audit.md` (`open-defects: 0`).

## Resume notes

Orchestrator, 2026-12-08: first pass. Clean clone of `plan/role-pilot` at 9cf8297. Image `los-demo:audit` built: 412 MB. Launcher started it with no other command; port `127.0.0.1:8000` only; user `los` (uid 10001); health `healthy`. Walks against the container: sample, appraiser, compliance-specialist and other-roles passed; loan-officer, customer-service-rep, credit-analyst and examiner failed, because the image has no `scripts/trace.py` and no `tests/` (rule titles "Not found", trace page 404). Repair step `r01-container-files` added; then build again and repeat from step 2.

Orchestrator, 2026-12-08: second pass after `r01-container-files`. Clean clone at ed73c1a; image 414 MB; launcher, `127.0.0.1` only, user `los`, `healthy`; all eight walks pass against the container; a stop and start keeps the data (demonstration date) and the session; the reset launcher gives new data and ends the session. New eyes: seven agents, one container each (ports 8001 to 8007), only the job aid, its images and the glossary. Each task of each job aid could be done. Defects found: screen text against the screen standard and two reports (step `r02-screen-text`), glossary gaps and job aid steps that do not match the screens (step `r03-glossary-and-aids`). After them: build again, run the walks against the container again, then write the record.

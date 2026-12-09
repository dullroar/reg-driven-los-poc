---
gist: "Read me when: you start, continue or review the plan that makes the product ready for a pilot by job role (role-pilot): roles, work lists, a simulated credit bureau, compliance marks, job aids, Swagger, a data dictionary and a container."
---

# Plan: role-pilot

This file is the high-level plan. The goal and the loop prompt are in `goal.md`. The detail of each step is in `steps/`. The folder `reference/` holds the research and the decisions:

| File | What it holds |
| --- | --- |
| `reference/findings.md` | The 25 findings of the research, with the evidence and the step that repairs each one. |
| `reference/decisions.md` | The decisions D-1 to D-8 that the specification does not give: the roles, the credit bureau, the scored decision, the compliance marks, the container, and what the plan does not build. |
| `reference/role-matrix.md` | Which role may call which operation. |
| `reference/screen-standard.md` | The standard for text for people: the language, the terms, the values on a screen, the compliance marks, the form of a job aid. |
| `reference/reg-v-1022-72-74.txt` | The text of 12 CFR 1022.72 to 1022.74, for the two notices of step `d06-score-notices`. |

## Approach

The product works, and the system test proves it through the API. The research opened each screen as each role in a browser. It found that the product is not ready for a person who is not a developer. This plan closes that gap in six lines of work.

1. **Repair what the research found.** Each finding of `reference/findings.md` has a step. A repair starts with a test that fails because of the finding.
2. **Job roles.** Three roles are new: the customer service representative, the appraiser and the examiner, who only reads. Each operation that changes data names its roles. An application has an assigned loan officer and a number that a person can read. The home page shows the work of the user.
3. **Scored loans.** A simulated credit bureau gives a credit report and a score. A scorecard recommends a decision for a small loan. A person with authority decides. The duties of the Fair Credit Reporting Act then apply in the demonstration: the score in the notice of action, the credit score disclosure, the check at the closing gate.
4. **Compliance for a reader.** A mark for each regime of each application, on one dashboard. A compliance file for one application, which an examiner can print. A page that says which report goes to which regulator.
5. **Clear text.** One glossary, one standard, two checks. Each screen shows labels, names and dates, not codes and IDs. Each screen shows only the acts that the role may do.
6. **Documents and delivery.** Swagger for each operation. A data dictionary of each table. A demonstration portfolio with an application in each stage and with each compliance mark. One job aid for each role, with images that a browser walk makes. A container with a launcher: one act, and the start page opens.

The main decisions:

- **The specification still decides.** Each new thing is a decision of the institution, recorded in `reference/decisions.md` and copied to `docs/institution/`. No step removes or weakens a duty of the specification. Where a step needs a reading, it writes an issue file and builds the more restrictive reading.
- **The specification stays current, and it leads.** Step `s01-spec-revision-3` applies the issue files of this plan to the specification, and step `s02-gist-sync-3` copies it to the public gist. The specification drives the code: a change needs a regulation source, a decision of the institution or a real defect of the text, and it stays inside the regulation. Code that differs from the specification with no such support is a code defect, not a reason to change the specification.
- **Simple wins.** Decision D-8 lists what the plan refuses to build. Three steps are useful and not necessary: `e05-hmda-lar-file`, `h02-feedback` and `t09-entry-forms`.
- **A job aid is a test.** Each job aid has a walk: a file that a tool runs in a real browser on a new demonstration database. The images of the job aid come from the walk, and each role has its own image folder. When a screen changes, the walk fails or the images change.
- **The demonstration data goes through the front door.** The portfolio calls the same operations as a person, with users who have the right roles. No step writes a row into the database to make a state.
- **Generated documents wait.** No step changes `docs/api.md`, `docs/openapi.json`, `docs/data-dictionary.md` or `docs/traceability.md`, but the step that makes each one and the last sync step. Thus steps in parallel do not conflict on them.
- **A fresh reader audits.** The gate of a step proves what the step was told to prove. Step `v03-container-audit` gives each job aid to an agent that knows nothing of the plan.

## Steps

| Step | Goal | Finding | Depends on | Done by |
| --- | --- | --- | --- | --- |
| `a01-setup` | Add the browser tool, the Swagger files and the HMDA field list | | none | operator |
| `b01-demo-clock` | Set the demonstration clock at load; the daily command reads it | F-01, F-18 | none | agent |
| `b02-deadline-rows-once` | One current row for each deadline of each subject | F-03 | none | agent |
| `b03-deadlines-final-status` | A final status for each legal deadline of a closed loan; explain the missed DL-03 | F-04, F-05 | b02 | agent |
| `b04-conditions-applicability` | A condition is open only when its rule says that it applies | F-06 | b03 | agent |
| `b05-ar14-consumer` | AR-14 is `not_applicable` for a consumer loan; close the task of a resolved rule | F-16 | none | agent |
| `t01-terms` | The glossary and the check of terms | F-11 | none | agent |
| `t02-ste-check` | The check of Simplified Technical English | | t01 | agent |
| `g02-data-dictionary` | The data dictionary of all tables, made by a script | | t02 | agent |
| `c01-roles` | Three new roles, role labels, the read-only rule, the institution decisions | | b01 to b05, t01, t02, g02 | agent |
| `c02-operation-roles` | Roles on each operation that changes data | F-08 | c01 | agent |
| `c03-assignment` | The loan officer and the representative of an application | F-22 | c02 | agent |
| `c04-application-number` | A number that a person can read | F-12 | c03 | agent |
| `e01-regime-status` | The compliance mark of each regime of an application | | c02 | agent |
| `c05-work-lists` | One operation that gives each user the work lists of their roles | F-15 | c04, e01 | agent |
| `t03-screen-helpers` | Labels, formats, names, allowed acts, clear errors, the text test | F-07, F-11, F-13, F-15 | c02 | agent |
| `t04-screens-applications` | The standard on the application screens | F-07, F-11, F-12 | t03, c04 | agent |
| `t05-screens-decision` | The standard on the decision screens | F-11, F-19 | t03 | agent |
| `t06-screens-closing` | The standard on the closing, disbursement and booking screens | F-07, F-11 | t03 | agent |
| `t07-screens-compliance` | The standard on the determination, event, task, fee and notice screens | F-11, F-19 | t03 | agent |
| `t08-screens-reports-admin` | The standard on the report, administration, fact and specification screens | F-11 | t03 | agent |
| `c06-home-work-lists` | The work lists on the home page | F-15 | c05, t03 | agent |
| `c07-appraiser-desk` | The appraiser desk and the independence checks | F-09, F-10 | t04 | agent |
| `d01-bureau` | The simulated credit bureau | F-17 | c02 | agent |
| `d02-credit-report-screens` | The credit reports of a party on the screens | F-17 | d01, c07 | agent |
| `d03-report-use` | Which report a decision and a pricing used | F-17 | d01, c04 | agent |
| `d04-scorecard` | The scorecard and the basis of a decision | F-17 | d03 | agent |
| `d05-decision-screen-scored` | The scorecard and the credit narrative on the decision screen | F-17 | d04, t05 | agent |
| `d06-score-notices` | The risk-based pricing notice, the credit score disclosure, DL-30 at the closing gate | F-17 | d04 | agent |
| `t09-entry-forms` | An entry form shows the fields that the user needs now | F-14 | d02, t08, d04 | agent |
| `e02-dashboard-screen` | The compliance dashboard | | e01, t03 | agent |
| `e03-compliance-file` | The compliance file of one application | | e01, t03 | agent |
| `e04-reports-page` | The reports by regime and regulator; the regulatory reporting document | | t08, e02, e03 | agent |
| `e05-hmda-lar-file` | The HMDA register as a file, with its gaps | F-20 | e04, a01 | agent |
| `g01-openapi` | A full OpenAPI description and the Swagger page | F-24 | t03, a01 | agent |
| `g03-demo-portfolio-core` | The demonstration portfolio: one application in each stage | F-02 | c06, c07, d05, d06, e01 | agent |
| `g04-demo-portfolio-compliance` | The applications that show each compliance mark | F-02 | g03 | agent |
| `h01-start-page` | The start page by job role and the help pages | | c06, g01 | agent |
| `h02-feedback` | Feedback from a tester on each page | | h01 | agent |
| `h03-demo-command` | One command that makes the demonstration and serves it | F-23 | g04, h01 | agent |
| `h04-container` | The container image and the launchers | | h03 | agent |
| `g05-capture-tool` | The tool that runs a walk in a browser and stores the images | F-25 | h03, a01, t02 | agent, else orchestrator |
| `j01-aid-loan-officer` | Job aid: Loan Officer | | g05, g04, d02, t09, e02, t01 | agent |
| `j02-aid-customer-service-rep` | Job aid: Customer Service Rep | | g05, g04, d02, t09, t07, t01 | agent |
| `j03-aid-credit-analyst` | Job aid: Credit Analyst | | g05, g04, d05, t04, t01 | agent |
| `j04-aid-appraiser` | Job aid: Appraiser | | g05, g04, c07, t01 | agent |
| `j05-aid-compliance-specialist` | Job aid: Compliance Specialist | | g05, g04, e04, t07, t08, t01 | agent |
| `j06-aid-examiner` | Job aid: Examiner | | g05, g04, e04, t08, t01 | agent |
| `j07-aid-other-roles` | Job aid: approver, closer, funding roles, administrator | | g05, g04, t05, t06, t08, t01 | agent |
| `k01-walk-findings` | Repair the defects that the walks found; complete the job aids | | j01 to j07, h02, h04, e05 | agent |
| `g06-reader-documents` | The reader documents, and what the product proves | F-21 | k01 | agent |
| `v01-system-test` | New system test cases; cycle 3 | | k01 and the feature steps | agent, else operator |
| `s01-spec-revision-3` | Apply the issue files of this plan to the specification (revision 3) | | v01, g06 | agent |
| `s02-gist-sync-3` | Copy the specification to the public gist; give the owner the deferred questions | | s01 | operator |
| `v02-sync-and-walk` | Each generated document current; the checks in CI; each walk and check again | | v01, g06, s02 | agent |
| `r01-container-files` | Put in the demonstration image each file that the product reads at run time (found by v03) | | v02 | agent |
| `r02-screen-text` | Repair the screen text and the reports that the new-eyes audit found wrong | | r01 | agent |
| `r03-glossary-and-aids` | Complete the glossary; make each job aid match the screens | | r02 | agent |
| `r04-glossary-terms` | Put the missing terms in the glossary (r03 could not change its source CSV) | | r03 | agent |
| `v03-container-audit` | Build and run the container; follow each job aid with new eyes | | v02, r01, r02, r03, r04 | orchestrator |
| `v04-audit` | The owner tries each role and approves | | v03 | owner |

## Parallelism

The plan has four narrow places and three wide ones.

- **Wide: the start.** `b01`, `b02` and `b05` touch different files. `t01`, `t02` and `g02` are in the lane `scripts` and run one after the other, beside the repairs. `b02`, `b03` and `b04` are in the lane `deadlines`.
- **Narrow: `c01` then `c02`.** They change the roles of each operation and many tests. Each one runs alone. Each later step depends on `c02`.
- **Wide: after `c02`.** Three lines run side by side: the data line (`c03`, `c04`, `e01`, `c05`), the screen line (`t03`, then `t05` to `t08` together) and the credit line (`d01`, `d03`, `d04`, `d06`). `d03` starts after `c04`, because the two lines change the same catalog test.
- **Narrow: the application screens.** `t04`, `c07`, `d02` and `t09` change the same route module and templates. They are in the lane `app-screens` and depend on each other in that order.
- **Narrow: the demonstration.** `g03`, `g04`, `h03` and `g05` run in that order.
- **Wide: the job aids.** `j01` to `j07` touch different files. Each walk starts its own server on a free port.
- **Narrow: the end.** `k01` touches the product widely and runs alone. Then `g06` and `v01` together, then `s01`, `s02`, `v02`, `v03`, `v04`.

Two rules keep steps in parallel apart: a step changes only the files in `touches`, and a step that adds a script is in the lane `scripts`, because each new script changes the generated index `scripts/AGENTS.md`.

## How to run the plan

### Orchestrator and workers

The owner's intent is a strong model as the orchestrator and a smaller model as the worker.

| Vendor turn | Orchestrator | Workers |
| --- | --- | --- |
| Claude | Opus | Sonnet |
| Codex | Sol | Terra |

The orchestrator session starts the driver and watches it. The driver does the mechanical part: worktrees, workers, gates, the check of `touches`, merges. `loop.yaml` gives each worker Sonnet at medium effort.

The orchestrator:

1. Does step `a01-setup` before the start, or while the first steps run. It needs the network and a change of `pyproject.toml`.
2. Starts the driver from the `ralph-looper` repository, from a clean `main`:
   `ralph-looper --repo <path to this repository> --plan role-pilot --agent claude --jobs 3`
3. Reads `--status`. When a step fails, reads its "Resume notes" and decides: start it again, correct its `touches`, split it into two step files, or ask the owner. It does not write the code of a step, and it never weakens a gate, a test or a control.
4. Runs the gate of a step from its own session when the sandbox of the loop refuses a tool that the step needs. This is probable for `g05-capture-tool` and the job aid steps (a browser and a port) and for `v01-system-test` (a port).
5. Does step `s02-gist-sync-3`: reads the diff of the specification against the rule of direction, gives the owner the deferred questions, and runs `python3 scripts/spec_sync.py push`.
6. Does step `v03-container-audit` itself, with agents that it starts from the session.
7. Stops for the owner at `v04-audit`.

All state is in the step files on the plan branch. An orchestrator of the other vendor continues from there with no hand-over text.

### Settings

`loop.yaml` sets 3 jobs, 4 attempts for each step, USD 15 for each step and USD 300 for the plan. The plan can stop at any time. Each step records its state in its own file.

### To remove a step that is not necessary

Before the start, delete the step file and remove its ID from each `depends_on` list that names it:

- `e05-hmda-lar-file`: named by `k01` and `v01`.
- `h02-feedback`: named by `k01` and `v01`. Remove the case of the feedback from the text of `v01`.
- `t09-entry-forms`: named by `j01` and `j02`.

Then run `python3 scripts/build_indexes.py` and `python3 scripts/check_context.py`.

## Risks

- **The sandbox of the loop refuses a browser or a port.** Then the steps with a walk stop with a clear note, and the orchestrator runs their gates. The step text says so. No step goes around the browser.
- **A change of roles breaks many tests.** Step `c02-operation-roles` runs alone, may change each test, and changes the acting user of a system test case where the role is wrong now. It changes no expected result.
- **Two steps in parallel touch one file.** The `touches` lists were checked for each pair of steps with no order between them, not only for the steps that are ready at the start. A conflict at a merge means that a list is wrong: correct it and run the step again.
- **A step meets a file outside `touches`.** The step writes the need under "Resume notes". The orchestrator adds the file to `touches` on the plan branch if no step in parallel touches it. For a step whose worktree exists, remove the worktree and its branch so that the driver starts it again from the plan head.
- **The marks call a correct loan "out of compliance".** The marks read the deadline rows. Steps `b02` to `b04` repair the rows first. The demonstration portfolio has tests for each mark, and the audit reads the dashboard.
- **The plan grows.** Decision D-8 is the limit. A wish that the audit finds goes to the record as an idea. It is not built in this plan.
- **A reader takes the demonstration for the truth.** The credit bureau is fictional and says so on each screen and notice. Each document says that the data is fictional and that nothing is legal advice. The launcher binds the port to the tester's own computer, because the product has no authentication.

## What the owner must still decide

This point does not block the loop. It changes what a compliance reader sees.

- The four questions of the system test (issue files `systest-o1` to `systest-o4`). Two of them give an `indeterminate` outcome on common loans, and thus a mark "Attention".

## What the owner decided on 2026-12-07

- A person records the scored decision. The scorecard gives only a recommendation (D-4).
- The compliance dashboard is simple: one line for each application and one mark for each regime (step `e02-dashboard-screen`).
- The Swagger documents must be complete and must stay current. Step `g01-openapi` proves each operation with a test and writes a memory for the agents that come later. Step `v02-sync-and-walk` adds the check to CI.
- The role labels of D-1 are accepted: the screens show "Loan Officer", and the glossary explains "Financial Services Officer".
- The name of the fictional credit bureau (D-3) and the limits of the scorecard (D-4) are approved.
- The first wording of the compliance marks (D-5) is approved. A later change is a change to `docs/institution/`.
- The examiner does not read the values of the monitoring information (D-1).
- The three steps that are useful and not necessary stay in the plan: `e05-hmda-lar-file`, `h02-feedback` and `t09-entry-forms`.

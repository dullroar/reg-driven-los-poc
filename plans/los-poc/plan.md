---
gist: "Read me when: you start, continue or review the plan that builds the regulation-driven loan origination proof of concept (los-poc)."
---

# Plan: los-poc

This file is the high-level plan. The goal and the loop prompt are in `goal.md`. The binding design is in `architecture.md`. The detail of each step is in `steps/`.

## Approach

The product is a small loan origination system for a Farm Credit System lender. One specification drives it: `docs/spec/regulation-driven-loan-origination-requirements.md`. Each data attribute, rule, deadline, gate, notice and control of the specification becomes data or code that names its specification ID, and a test that names the same ID. A script (`scripts/trace.py`) proves that no ID is lost.

The main decisions:

- **Python 3.12 and `uv`.** One language for the rules, the web application and the tools. Agents never call `uv` directly: `python3 scripts/dev.py` is the only entry point (`check`, `test`, `fmt`, `lint`, `los`, `run --`).
- **Server-rendered HTML, no desktop shell.** FastAPI and Jinja2 templates give plain forms and tables, like the terminal screens of many loan systems, with one modern style sheet. There is no Electron and no JavaScript build. The reader sees the path from a regulation to a screen without a front-end framework in the way.
- **Headless first.** The product works with no screens. Each thing that a client can do is one registered operation in `src/los/operations/`. A JSON API over HTTP gives one route to each operation (`los serve-api`). The screens are one more client: they call the same operations and import nothing else from the product. So there is no function of a screen that an API call does not give, and `scripts/check_api_parity.py` proves it from the source. The API steps (`h`) come before the screen steps (`d`), and one test takes a loan from first contact to booking with API calls alone.
- **SQLite and CSV.** The catalog (entities, attributes, code sets), the parameters, the deadline rules, the notices and the demonstration scenarios are CSV files in `data/`. `los init-db` and `los load` put them into one SQLite file. The Python standard library `sqlite3` module and plain `.sql` files are the storage layer: no ORM.
- **Rules are pure functions.** A rule reads facts through one context object and returns an outcome, a rationale and citations. A missing fact gives `indeterminate`, never a guess. This makes each rule a small, independent unit, which is what lets a batch draft it.
- **The catalog is data.** A new attribute is a CSV row; the forms and the views follow. A new rule, deadline, gate or notice is one new file with a decorator. `docs/extending.md` (step `g05`) shows how. This is what makes the proof of concept a base for a real product.
- **The specification changes with the work.** A step that finds a fault in the specification writes an issue file in `docs/spec/issues/`. Two steps (`c20`, `g01`) apply the open issues to the specification. After each, the operator copies the specification to the public gist with `python3 scripts/spec_sync.py push`. `scripts/spec_sync.py check` fails when the two copies differ.
- **The institution decisions are working assumptions.** The specification leaves questions to the institution, its counsel and its compliance officer. `records/institution-decisions.md` answers each one from what real institutions and agencies published, with the source. Step `a03` turns that record into parameters and into `docs/institution/`. No lawyer has reviewed the answers.
- **The gates were written before the plan runs.** Each check script that a gate uses is already in `scripts/` and has tests. A step never writes its own gate, and no step adds a script. So the generated index `scripts/AGENTS.md` does not change during the loop, and parallel steps do not conflict on it.

## Steps

The letter of a step ID is its group: `a` foundation, `b` applicability rules, `c` process layer and services, `h` operations and the HTTP API (the headless product), `d` web screens, `e` scenarios and acceptance tests, `f` review, `g` documents and finish. The `h` steps run before the `d` steps: a screen step depends on the API step of its area.

| Step | Goal | Depends on | Done by |
| --- | --- | --- | --- |
| `a01-catalog` | Turn the data definitions of the specification into the catalog files | none | agent |
| `a02-foundation` | Write the value types, the specification marker, the clock and the command frame | none | agent |
| `a03-institution` | Record the institution decisions and write the parameter files | none | agent |
| `a04-db` | Build the database layer: connection, schema, fact table and generated views | a01, a02 | agent |
| `a05-facts` | Write the fact store: every value with its source, never overwritten | a04 | agent |
| `a06-loader` | Load the reference files and the seed scenarios from CSV into the database | a05 | agent |
| `a07-params` | Write the effective-dated parameters with dual approval of changes | a03, a04 | agent |
| `a08-calendars` | Write the three calendars and the day counting rules | a02, a03 | agent |
| `a09-rules-base` | Put the rule contract in place, with two worked rules and the determination store | a05, a07 | agent |
| `a10-runtime` | Write the runtime object and the plug-in discovery | a06, a07, a08 | agent |
| `b00-wave-rules` | Get batch drafts of the 17 remaining rules and their tests | a01, a03, a09 | script |
| `b02-ar02-dwelling-flags` | AR-02: Dwelling flags | b00 | script, then agent |
| `b04-ar04-trid-coverage` | AR-04: TRID coverage | b00 | script, then agent |
| `b05-ar05-hpml` | AR-05: Higher-priced mortgage loan | b00 | script, then agent |
| `b06-ar06-reg-b-notice-regime` | AR-06: Regulation B notice regime | b00 | script, then agent |
| `b07-ar07-reg-b-appraisal-and-monitoring` | AR-07: Regulation B appraisal copies and monitoring information | b00 | script, then agent |
| `b08-ar08-hmda` | AR-08: HMDA reportability | b00 | script, then agent |
| `b09-ar09-fca-eir-disclosure` | AR-09: FCA effective interest rate disclosure | b00 | script, then agent |
| `b10-ar10-eligibility-class` | AR-10: Eligibility class | b00 | script, then agent |
| `b11-ar11-scope-of-financing` | AR-11: Scope of financing | b00 | script, then agent |
| `b12-ar12-territory` | AR-12: Territory | b00 | script, then agent |
| `b13-ar13-collateral-evaluation-type` | AR-13: Collateral evaluation type | b00 | script, then agent |
| `b14-ar14-ybs` | AR-14: Young, beginning and small farmer flags | b00 | script, then agent |
| `b15-ar15-lending-limit` | AR-15: Lending limit and attribution | b00 | script, then agent |
| `b16-ar16-flood` | AR-16: Flood determination, insurance and escrow | b00 | script, then agent |
| `b17-ar17-fcra-adverse-action` | AR-17: FCRA adverse action content | b00 | script, then agent |
| `b18-ar18-risk-based-pricing` | AR-18: Risk-based pricing notice | b00 | script, then agent |
| `b19-ar19-hvcre` | AR-19: High volatility commercial real estate | b00 | script, then agent |
| `c01-calc` | Write the calculations: APR, effective interest rate, APOR lookup, rate spread, LTV | a06, a07 | agent |
| `c02-events` | Write the event log, the tasks and the derived TRID application event | a10 | agent |
| `c03-states` | Write the application state machine | c02 | agent |
| `c04-deadlines-engine` | Write the deadline engine and the TRID deadlines | c02, a09 | agent |
| `c05-deadlines-notice-clocks` | Add the deadlines of notices, appraisal copies, credit review and the HMDA register | c04 | agent |
| `c06-deadlines-conditions` | Add the deadlines that are conditions before an act, and the waiver rule | c04 | agent |
| `c07-rule-engine` | Write the rule engine: run the rules in order, store determinations, re-evaluate on a changed fact | a09, c02 | agent |
| `c08-decision` | Write the credit decision with delegated authority, exceptions and separation of duties | c03, c07 | agent |
| `c09-notices-core` | Write the notice engine and the first three notices | c02 | agent |
| `c10-notices-rest` | Add the notices N-04 to N-11 | c09, c01 | agent |
| `c11-monitoring` | Write the restricted store for monitoring information | a10, a09 | agent |
| `c12-gates-decision` | Write the gate frame and the gates before fees, verification, decision and adverse action | c08, c09, c04 | agent |
| `c13-closing` | Write closing, disbursement and booking with their gates and the origination snapshot | c12, c05, c06 | agent |
| `c14-reports` | Write the HMDA register, the YBS report, the lineage query, the interface batch control and the board report | c11, c12, c05 | agent |
| `c15-retention` | Write the record retention rules | c09 | agent |
| `c16-services-intake` | Write the services that take an application from first contact to underwriting | c01, c03, c04, c07, c09, c11 | agent |
| `c17-services-review` | Write the services for the decision notice, credit review and the daily job | c16, c05, c08, c10, c12 | agent |
| `c20-spec-revision-1` | Apply the open specification issues to the specification (first revision) | c13, c14, c15, c17, a03, all rule steps `b02` to `b19`, `h04` to `h09`, `d04` to `d06` | agent |
| `c21-gist-sync-1` | Operator: copy the revised specification to the public gist | c20 | operator |
| `d01-web-shell` | Write the web application shell: app, sign-in, layout, style sheet | h01 | agent |
| `d02-web-forms` | Write the forms that the catalog drives, the fact history and the page that says why a field exists | d01, h02 | agent |
| `d03-web-application` | Write the application screens: intake, parties, credit requests, collateral, pricing | d02, h03 | agent |
| `d04-web-compliance-panels` | Write the compliance panels: determinations, deadlines, events, notices | d03, h04 | agent |
| `d05-web-decision-closing` | Write the screens for the decision, credit review, closing, disbursement and booking | d03, h05, h06 | agent |
| `d06-web-admin` | Write the compliance and administration screens: restricted data, reports, parameters, clock, specification browser | d02, h07, h08 | agent |
| `e00-wave-acceptance` | Get batch drafts of the 22 acceptance tests | e01, e02 | script |
| `a06a-loader-expected` | Make the loader skip `expected.csv` in a scenario folder | a06 | agent |
| `a06b-test-seed-fixture` | Give the tests of code a fixed copy of the seed, so the seed steps can change `data/seed` | a06a | agent |
| `e01-seed-consumer` | Write the consumer scenarios: rural home, higher-priced purchase, flood, HMDA | c20, a06a, a06b | agent |
| `e02-seed-agricultural` | Write the agricultural and commercial scenarios | c20, a06a, a06b | agent |
| `e03-acceptance-trid` | Acceptance tests of the TRID timing and fee rules | e00 | script, then agent |
| `e04-acceptance-coverage` | Acceptance tests of coverage, HPML and re-evaluation | e00 | script, then agent |
| `e05-acceptance-fca` | Acceptance tests of the Farm Credit rules and credit review | e00 | script, then agent |
| `e06-acceptance-capital-flood-hmda` | Acceptance tests of HVCRE, flood, the HMDA register and restricted data | e00 | script, then agent |
| `e07-controls` | Write the tests of the seven internal controls | e03, e04, e05, e06 | agent |
| `e08-traceability` | Close the traceability: every specification ID has code and a test, or a recorded reason | e07 | agent |
| `f00-wave-review` | Get batch reviews of the code against the specification | e08, d04, d05, d06, h09 | script |
| `f01-review-rules-consumer` | Review of rules-consumer: check each finding, repair what is real | f00 | Codex, else Claude |
| `f02-review-rules-fca` | Review of rules-fca: check each finding, repair what is real | f00 | Codex, else Claude |
| `f03-review-deadlines` | Review of deadlines: check each finding, repair what is real | f00 | Codex, else Claude |
| `f04-review-workflow` | Review of workflow: check each finding, repair what is real | f00 | Codex, else Claude |
| `f05-review-data-controls` | Review of data-controls: check each finding, repair what is real | f00 | Codex, else Claude |
| `f06-review-notices-web` | Review of notices-web: check each finding, repair what is real | f00 | Codex, else Claude |
| `f07-review-api` | Review of api: check each finding, repair what is real | f00 | Codex, else Claude |
| `g01-spec-revision-2` | Apply the open specification issues to the specification (second revision) | f01, f02, f03, f04, f05, f06, f07 | agent |
| `g02-gist-sync-2` | Operator: copy the final specification to the public gist | g01, c21 | operator |
| `g03-wave-docs` | Get batch drafts of the walkthrough pages | g01 | script |
| `g04-walkthrough` | Write the walkthrough: from a regulation to working code, in seven pages | g03 | script, then agent |
| `g05a-load-discover` | Make `los load` run the plug-in discovery, so the event types and delegations load | a06b | agent |
| `g05-reader-docs` | Write the reader documents: README, architecture, how to extend, demonstration script, document index | g04, d04, d05, d06, h09, g05a | agent |
| `g06-ci` | Add the specification checks to continuous integration | e08 | agent |
| `g06a-check-catalog-tables` | Make `check_catalog.py` read the table of 3.14 by column name and ignore notes in the code sets | g01 | agent |
| `g07-verify` | Verify the whole product and write the verification record | g02, g05, g06, c21, g06a | agent |
| `g08-audit` | Operator: read the product, run the demonstration, approve | g07 | operator |
| `h01-api-core` | Write the operation registry, the HTTP API and the headless commands | a10 | agent |
| `h02-api-facts` | Write the operations for the catalog, the facts and the reason for each field | h01, c16 | agent |
| `h03-api-applications` | Write the operations for intake: applications, parties, credit requests, collateral, pricing, valuations | h02, c16 | agent |
| `h04-api-compliance` | Write the operations for determinations, deadlines, events, tasks, notices and fees | h01, c17, c06 | agent |
| `h05a-decision-services` | Write the service functions for underwriting exceptions, the review of reasons and the two acts of a compensating control | c12, c17 | agent |
| `h05-api-decision` | Write the operations for underwriting, the credit decision, the notice of action and credit review | h01, c17, h05a | agent |
| `h06-api-closing` | Write the operations for closing, disbursement and booking | h01, c13, c17 | agent |
| `h07-api-reports` | Write the operations for restricted data and the regulatory reports | h01, c14, c15, c17 | agent |
| `h08-api-admin` | Write the operations for parameters, the daily job, and the specification, traceability and decision pages | h01, c14, c15, c17 | agent |
| `h09-headless-scenario` | Prove the headless product: one loan from first contact to booking by the API alone | h03, h04, h05, h06, h07, h08 | agent |

## Parallelism

- Each step runs in its own worktree and branch. The driver merges a step into the plan branch when its gate passes. Steps that run at the same time never touch the same file: each step writes its own data files (`attributes.d/<step>.csv`, `parameters/<step>.csv`, `deadline_rules/<step>.csv`, a schema file with its own number) and its own issue files.
- `a01`, `a02` and `a03` start together. After the foundation, three threads run side by side: the 17 rule steps, the process layer, and the API frame (`h01`) with the web shell (`d01`) after it.
- The 17 rule steps are independent of each other. With 4 jobs the driver runs 4 at a time.
- `c05` and `c06` run together, and so do `c09` with `c03`, `c04` and `c07`. The API steps `h02` to `h08` run beside each other as soon as their process steps are done: each one writes its own operation modules. `d04`, `d05` and `d06` run together.
- The steps of lane `integration` (`c20`, the acceptance steps, `e07`, `e08`, the review steps, `g01`) can repair code in any layer, so they run one at a time. They do not touch `src/los/web`, so a web step can run beside them. They can touch `src/los/operations`: a repair of a service can need a repair of the operation that calls it. The screens see no change, because a screen knows only the operation. `h09` is in this lane too.
- The operator steps (`c21`, `g02`) do not hold other work. Only `g07` waits for them.

## How to run the plan

1. Start from a clean `main` that contains this plan. Start the driver from the `ralph-looper` repository:
   `ralph-looper --repo <path to this repository> --plan los-poc --agent claude --jobs 4`
2. `loop.yaml` sets Sonnet at medium effort, 4 attempts for each step, USD 15 for each step and USD 450 for the plan.
3. The driver stops and waits at an operator step. Do what the step file says, then start the driver again. `--status` shows the state at any time.
4. The plan can stop at any time. Each step records its state in its own file, so a new start continues from the files alone.

The loop agents have no credentials and no network tools. They do not push. Pushing, the gist and the pull request are for the owner.

### Orchestrator and workers

The plan has two kinds of work. Step work is one step file in one worktree: a worker model does it. Orchestration is all the rest: choose the steps that are ready, give each one to a worker, prove the result, merge, and decide what to do with a step that is blocked. The owner's intent is a strong model as the orchestrator and a smaller model as the worker:

| Vendor turn | Orchestrator | Workers |
| --- | --- | --- |
| Claude | Opus | Sonnet |
| Codex | Sol | Terra |

There are two ways to run it. The step files, the gates and the rules are the same in each.

**With the driver.** The orchestrator session starts `ralph-looper` (command above) and watches it. The driver does the mechanical part: worktrees, workers, gates, the check of `touches`, merges. It starts each worker with the model of `loop.yaml` (`claude_model_standard: sonnet`; for a Codex turn, set `codex_model_standard` to the model ID of Terra). The orchestrator reads `--status`, reads the `Resume notes` of a step that failed, and decides: start again, split the step, or ask the owner.

**With sub-agents of the orchestrator session, and no driver.** The orchestrator does the work of the driver by hand, with the same rules:

1. All work is on the plan branch `plan/los-poc`, in a worktree. Never on `main`.
2. A step is ready when its `status` is `pending` and each step in `depends_on` is `done`. Start ready steps together only when their `touches` do not overlap and they are not in the same lane (a lane other than `none` runs one step at a time).
3. One worktree and one branch for each step: `git worktree add -b step/los-poc/<step id> <path> plan/los-poc`.
4. Give the worker the loop prompt of `goal.md`, the path of the step file and the path of the worktree. One step for each worker. A worker does not start workers.
5. When the worker returns, do not trust its report. Run the `gate` command of the step in the step worktree yourself. Compare `git diff --name-only plan/los-poc` with `touches` (the step file and the generated indexes are always allowed). A file outside `touches`, or a changed gate, fails the step.
6. On success: set `status: done` and `evidence: "gate passed <date> (orchestrator-verified)"` in the step file, commit, merge the step branch into `plan/los-poc` with `--no-ff`, remove the worktree. A merge conflict fails the step: the `touches` lists were wrong, so correct them and run the step again.
7. On failure: give the worker the output of the gate, 4 attempts at most. Then write what remains in `Resume notes`, leave the step `pending`, and continue with steps that do not depend on it.
8. A step with `agent: script`: run its `run` command yourself in the step worktree, then the gate. If the gate fails and the step names a `fallback`, give the step to a worker. The batch waves need the API key in the environment of the orchestrator; a worker never gets it.
9. A step with `agent: operator` is for the owner. Stop and ask.
10. The orchestrator does not write the code of a step, and it never weakens a gate, a test or a control to make a step pass. If a step is too large for the worker, split it into two step files with their own `touches` and gates.

**Turns between vendors.** All state is in the step files on the plan branch, so an orchestrator of the other vendor continues from there with no hand-over text. The review steps `f01` to `f07` want a reviewer from the other model family than the author of the code: after a Claude turn, give them to Terra workers; after a Codex turn, give them to Sonnet workers.

### Other vendors

- **Codex for the whole plan:** start with `--agent codex`, and change the fallback of the script-first steps: `sed -i 's/^fallback: claude/fallback: codex/' plans/los-poc/steps/*.md`. Commit that change before the start.
- **Two vendors in one run (the default):** an agent of one vendor writes the code, and the seven review steps (`f01` to `f07`) name `agent: codex` with `fallback: claude`. The second vendor checks each finding of the batch review against the code and repairs what is real. If Codex is not installed, the driver uses the fallback.
- On a usage limit the driver says so. Start again with the other agent; the work continues from the step files.

## Batch waves

Four steps send work to the Anthropic Message Batches API at half price, with the shared context cached: `tools/batch_wave.py` and the manifests in `waves/`.

| Wave | Step | Requests | What comes back | Cost cap |
| --- | --- | --- | --- | --- |
| rules | `b00` | 34 | For each of 17 rules: one draft of the module, and one draft of the tests from a second, independent request | USD 30 |
| acceptance | `e00` | 22 | One draft test file for each acceptance test of specification section 11 | USD 40 |
| review | `f00` | 7 | Findings for seven areas of the code (the seventh is the operations and the API), each compared with the specification | USD 30 |
| docs | `g03` | 8 | Seven walkthrough pages and their index | USD 30 |

How a wave fits the loop:

- A wave step has `agent: script`. The driver runs it; no agent is needed. The driver runs on the owner's machine, so the script can read the API key. The key comes from the environment variable `ANTHROPIC_API_KEY`, else from the command in `LOS_BATCH_KEY_CMD`. It is never written or printed.
- The drafts are tracked files in `plans/los-poc/drafts/<wave>/`. Each later step finds them in its own worktree.
- A step that uses a draft is script-first: `agent: script` copies the draft into place and formats it, and the gate decides. A draft that passes costs no agent time. When the gate fails, the driver starts the `fallback` agent in the same worktree; it repairs or replaces the draft.
- A wave never blocks the plan. With no key, a cost over the cap, a vendor error or a wait of more than 70 minutes, the record says `no-draft` for each unit, and the steps go to an agent as usual.
- The rule module and its tests come from two requests that do not see each other. The design fixes each name that both need. A fault in one of them shows as a failed test, not as two files that agree on a wrong reading.
- A wave that was submitted continues after a stop: the batch ID is in `drafts/<wave>/batch.json`.

`python3 tools/batch_wave.py estimate --wave plans/los-poc/waves/<wave>.json` prints the cost estimate of a wave with no key and no network, when the files that the wave reads exist.

What does not go to a batch: steps that change shared code in a sequence (the foundation, the engines, the services, the operations, the web screens). A batch request can not run a gate or read the result of the step before it, and these steps need both.

## Risks

- **A batch draft reads the specification wrongly, and its tests agree with it.** The module and the tests come from independent requests. The acceptance tests come from a third. The review wave compares the code with the specification a fourth time, and a second vendor checks the findings.
- **A screen goes around the API.** The import rule is a gate of each screen step and of CI: a module in `src/los/web/` that imports a service, the workflow or the database fails `scripts/check_api_parity.py`. A screen step that needs more adds an operation with an API test, in its own file.
- **The API is complete on paper and not in fact.** `h09` drives one loan from first contact to booking with HTTP calls alone and must satisfy each gate on the way. The review wave reads the operations for roles and restricted data.
- **A step is too large for a small model.** Each step names the files to read, the names to use and the files that earlier steps wrote. A step that fails 4 times stops the plan for that branch of the graph; the Resume notes say what remains. Split the step and start again.
- **Parallel steps conflict in a merge.** The `touches` lists do not overlap for steps that can run together, and the driver checks them. Shared lists (the catalog, the parameters, the deadline rules) are folders with one file for each step.
- **The specification and the code drift apart.** `scripts/trace.py coverage --strict` and `reqs --strict` are gates of `e08`, `g07` and CI. An ID with no code needs a row in `docs/spec/deferred.csv` with a reason.
- **An institution decision is wrong.** Each one is a parameter with a decision ID, not a number in the code. A counsel changes the value and the decision record; the tests that name the parameter show the effect.
- **An annual figure is out of date.** The annual tables hold the figures for 2026 and 2027 that were published on 2026-12-04. `records/institution-decisions.md` Part 3 lists what a person must verify.
- **The gist and the repository differ.** `scripts/spec_sync.py check` is the gate of the two operator steps and a part of CI.
- **Cost.** The caps are in `loop.yaml` and in each wave manifest. The four waves can cost USD 130 at most. The driver stops a step at USD 15 and the plan at USD 450.

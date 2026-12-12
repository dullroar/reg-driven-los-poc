# Goal of the demo correctness plan

## Ralph loop prompt

Use this prompt for each loop iteration. It has no chat history, so keep it complete.

Run note: two full test runs in worker sandboxes did not finish. For this launch, workers run the focused and static checks in their worktree and commit the candidate. The orchestrator reviews the candidate and releases that exact commit to the driver. The driver runs the full, unchanged gate outside the worker sandbox. No worker reports the step as done before that gate and the scope check pass.

> You work on plan `demo-correctness` in this repository. Read `AGENTS.md`, then `plans/archive/demo-correctness/goal.md` and `plans/archive/demo-correctness/plan.md`.
> Open the step file you were given. Read its "Resume notes" and the history of the worktree. Work only in the worktree you were given, on its branch.
> Do only that step. Change only the files in `touches`. Check first whether later work already fixed the finding.
> Read the files that the step names under "Read first". The folder `plans/archive/demo-correctness/reference/` holds the owner decisions (`owner-decisions.md`) and the notes with the text of the regulations. You have no web access. The notes are your only source of regulation text. Follow them. Do not change them. Do not cite a paragraph that the notes and the specification do not hold.
> The specification (`docs/spec/regulation-driven-loan-origination-requirements.md`) decides what the product must do. Read only the sections that your step names. The specification leads the code. Only a specification step (`s01`, `a01`, `a02`, `b01`, `c01`, `c04`, `t01`, `t02`, `z01`) changes it.
> If the specification is wrong, silent or unclear for your step, do not guess silently. Write an issue file in `docs/spec/issues/` in the form below, build the more restrictive reading, and continue.
>
> ```markdown
> ---
> id: <step-id>-<short-name>
> spec_ids: [AR-05, DL-16]
> kind: gap | contradiction | error | unclear | improvement
> status: open
> ---
> ## What the specification says
> ## The problem
> ## What this step did (the working assumption, the more restrictive reading)
> ## Proposed change to the specification
> ```
>
> The product must work with no screens. Each thing that a client can do is one operation in `src/los/operations/` with `@operation`, with a test in `tests/api/` that carries `pytest.mark.operation`. A screen in `src/los/web/` calls operations and imports nothing else from the product. Keep rules in the rules, the services and the operations, never in a screen.
> For a repair, first write a test that fails because of the finding. Then repair the code in the smallest way. The test stays. Use fictional cases. Each name of a person or a business is invented.
> Code that carries out a specification ID names it with `@implements("<ID>")`, and its test carries `pytest.mark.spec("<ID>")`. A requirement is not built by a catalog row alone when its text names a calculation, a determination or a delivery.
> When your step builds a requirement that `docs/spec/deferred.csv` lists, remove its row. Do not remove another row.
> If your step adds a table or a column to `src/los/db/schema/`, describe each one in your own file `data/reference/system_tables.d/<step-id>.csv` (header `table,column,description`; an empty `column` describes the table). If it adds attributes, code sets, entities, parameters or deadline rules, use your own file `<step-id>.csv` in the folder of that kind in `data/reference/`.
> If your step adds an operation that names roles, add its roles in your own file `tests/api/operation_roles.d/<step-id>.csv` (see the files there). Do not edit the lists in `tests/api/test_operation_roles.py`.
> Keep the generated documents current in each code step. After a change to an operation, run `python3 scripts/dev.py run -- python scripts/gen_api_docs.py` (see `memory/api-documents-stay-current.md`). After a change to the catalog or the schema, run `python3 scripts/gen_data_dictionary.py`. After a new term on a screen, add it to `data/reference/terms.csv` and run `python3 scripts/check_terms.py --write-glossary`.
> Change an expected result in `test-cases/` or in a seed `expected.csv` only when the specification text of your step demands the new result. Record the old and the new result under "Record".
> Text for a person (a screen, a label, an error, a job aid) follows `plans/archive/role-pilot/reference/screen-standard.md`. Write code comments and documents in Simplified Technical English.
> The tools are repository scripts that you run with `python3`: `python3 scripts/dev.py test`, `fmt`, `lint`, `check`, `los`, `run -- <command>`. Do not call `uv`, `pip` or `pytest` directly. Do not change `pyproject.toml` or `uv.lock`. Do not change a script in `scripts/`, a workflow or `controls.toml`.
> Run `python3 scripts/dev.py fmt`, then the `gate` command from the repository root. The gate runs all tests and the repository checks, so a failure can come from an earlier step: find the cause and fix it in the smallest way. Do not weaken, skip or delete the gate or a test that the specification supports.
> When the gate passes, write the command, the result, the date and the decisions that later steps need under "Record" in the step file, and commit.
> If you cannot finish, write what remains under "Resume notes" in the step file, and commit.
> If you are blocked, or a tool that the step needs is refused, write the failed check and the necessary decision under "Resume notes". Do not guess.
> Never write secrets, personal data or personal paths in any file. Only the operator publishes the specification to the gist. Leave pushing to the owner.

## Goal

A person can take the existing 20-minute tour, find an exception, explain the obligation from its source, and see which person can fix it. The answer must survive a change of borrower, property, date or delivery evidence.

On 2026-12-09 the owner added work that was not done and not planned (see `reference/owner-decisions.md`). When the plan is done, the product also:

- gives the answer that the owner decided for each open question of the system test and of the earlier revisions;
- records guarantees, the office and the originator, an industry class, an HVCRE reclassification and one risk-rating scale;
- decides RESPA and Military Lending Act coverage and tracks their origination duties;
- shows the 15 screen ideas of the last audit;
- builds the content of the Loan Estimate and the Closing Disclosure, the closing-cost tolerances, the APR of irregular loans, an escrow estimate, the debt-to-income ratio and the ability-to-repay determination.

## Done when

- The cases in [the plan](./plan.md) agree from rule to operation to screen. Legal findings, institutional targets and simulated outputs have distinct labels.
- Each owner decision D-1 to D-17 has specification text, code and tests, or the record says why not (D-13 and D-15 build nothing).
- Each command of the gate of step `v01-retest` passes: lint and all tests, the repository checks, the strict trace of each specification ID, the walks of the job aids, the system test and the check that the specification equals the gist.
- No issue file is `open`. `plans/archive/demo-correctness/records/owner-to-decide.md` lists each question that waits for the owner or for counsel.
- The final record says that this plan has automated evidence only. People test the product in a separate plan (decision D-15).

## Scope

Use the existing fictional lender, portfolio, staff roles and desktop screens. The disclosures have the content of the Loan Estimate and the Closing Disclosure, not the page layout of the official forms. The HMDA register stays a draft until its validation passes.

## Out of scope

- Security: authentication, encryption of the tax ID, a review of role-based access (decision D-13).
- OFAC screening, the SAFE Act, the Servicemembers Civil Relief Act, state law, CECL, the Call Report, FATCA, the general ledger (decision D-17).
- Real connections to other systems, a portal for applicants, loan servicing, production filing, new job roles.
- A test by people. It comes in a separate plan (decision D-15).

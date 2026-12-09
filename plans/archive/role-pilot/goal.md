# Goal: make the product ready for a pilot by job role

## Ralph loop prompt

Use this prompt for each loop iteration. It has no chat history, so keep it complete.

> You work on plan `role-pilot` in this repository. Read `AGENTS.md`, then `plans/archive/role-pilot/goal.md` and `plans/archive/role-pilot/plan.md`.
> Open the step file you were given. Read its "Resume notes" and the worktree history. Work only in the worktree you were given, on its branch.
> Do only that step. Change only the files in `touches`.
> Read the files that the step names under "Read first". The folder `plans/archive/role-pilot/reference/` holds the findings of the research (`findings.md`), the decisions of the owner (`decisions.md`), the role matrix (`role-matrix.md`) and the standard for text for people (`screen-standard.md`). Follow them. Do not change them.
> The specification (`docs/spec/regulation-driven-loan-origination-requirements.md`) decides what the product must do. Read only the sections that your step names. `plans/archive/los-poc/architecture.md` decides how the code is built: the layers, the import rules, the fact pattern.
> The product must work with no screens. Each thing that a client can do is one operation in `src/los/operations/` with `@operation`, with a test in `tests/api/` that carries `pytest.mark.operation`. A screen in `src/los/web/` calls operations and imports nothing else from the product. Do not go around that rule.
> For a repair, first write a test that fails because of the finding. Then repair the code in the smallest way. The test stays.
> Code that carries out a specification ID names it with `@implements("<ID>")`, and its test carries `pytest.mark.spec("<ID>")`.
> This plan adds things that the specification does not hold: job roles, a simulated credit bureau, a scorecard, compliance marks. They are decisions of the institution (`decisions.md`). They never remove or weaken a thing that the specification demands. If your step needs a reading that the specification and `decisions.md` do not give, do not guess silently. Write the issue file that your step names, in this form, build the more restrictive reading, and continue. Do not edit the specification: only step `s01-spec-revision-3` edits it, from the issue files.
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
> The tools of this plan are repository scripts that you run with `python3`: `python3 scripts/dev.py test`, `python3 scripts/dev.py fmt`, `python3 scripts/dev.py lint`, `python3 scripts/dev.py check`, `python3 scripts/dev.py los`, `python3 scripts/dev.py run -- <command>`. Do not call `uv`, `pip` or `pytest` directly. Do not change `pyproject.toml` or `uv.lock`.
> Do not change `docs/api.md`, `docs/openapi.json`, `docs/data-dictionary.md`, `docs/traceability.md` or `docs/README.md` unless your step names the file in `touches`. Step `v02-sync-and-walk` makes them current at the end.
> If your step adds a table or a column to `src/los/db/schema/`, describe each one in your own file `data/reference/system_tables.d/<step-id>.csv` (header `table,column,description`; an empty `column` describes the table). Do not change `data/reference/system_tables.csv`.
> If your step adds an operation that names roles, add its roles from the role matrix in your own file `tests/api/operation_roles.d/<step-id>.csv` (see the `README.md` there). Do not edit the lists in `tests/api/test_operation_roles.py`.
> Do not change the expected results in `test-cases/`. Only the steps that name `test-cases/` in `touches` change it.
> Text for a person (a screen, a label, an error, a job aid) follows `plans/archive/role-pilot/reference/screen-standard.md`. Write code comments and documents in Simplified Technical English.
> Run `python3 scripts/dev.py fmt`, then the `gate` command from the repository root. If the gate fails, find the cause and fix it. Do not weaken, skip or delete the gate or a test that the specification supports.
> When the gate passes, write the command, the result, the date and the decisions that later steps need under "Record" in the step file, and commit.
> If you cannot finish, write what remains under "Resume notes" in the step file, and commit.
> If you are blocked, or a tool that the step needs is refused, write the failed check and the necessary decision under "Resume notes". Do not guess.
> Never write secrets, personal data or personal paths in any file. Each name of a person or a business in the demonstration data is invented.
> Leave pushing and publication to the owner.

## Goal

The product of plan `los-poc` proves that a working loan origination system can come from the regulations. It is not ready for people who are not developers: the first screen shows no work, the screens show codes, each role sees the same pages, and no document tells a person in a job role what to do.

When this plan is done, a person in one of six job roles can start the product with one act, choose the role, and do the work of that role on fictional loans with a job aid. The six roles are the loan officer (Financial Services Officer), the customer service representative, the credit analyst, the appraiser, the compliance specialist and the examiner. A compliance reader sees on one page which applications are in and out of compliance in each regime, and goes from each mark to the rule, the facts and the citation. A developer reads the API in Swagger and the tables in a data dictionary. Each defect that the research found is repaired.

The product stays simple. Each "must do" of the specification stays. A later team adapts the product to the business of one institution.

## Done when

- `python3 scripts/dev.py check` passes: lint and all tests.
- `python3 test-cases/run.py` passes all cases, with the new cases for the roles, the credit bureau, the scored decision and the compliance marks. `test-cases/results/` has the record and the summary of cycle 3.
- `python3 scripts/dev.py run -- python tools/capture_screens.py --all` passes: each job aid walk runs in a browser on a new demonstration database, and each image of each job aid is made by it.
- `docs/job-aids/` holds one job aid for each of the six job roles and one for the other roles, each with one image or more for each main screen.
- `docs/openapi.json` and `docs/data-dictionary.md` are equal to what their scripts make. The Swagger page opens at `/api/docs` with no file from another host.
- The page `/compliance/dashboard` shows one row for each application and one mark for each regime. The demonstration portfolio has one application or more for each of the four marks.
- `python3 scripts/check_context.py`, `python3 scripts/check_api_parity.py --docs`, `python3 scripts/check_catalog.py`, `python3 scripts/check_parameters.py`, `python3 scripts/check_issues.py`, `python3 scripts/trace.py coverage --strict` and `python3 scripts/trace.py reqs --strict` pass.
- `docs/spec/CHANGELOG.md` has the entry of revision 3 (or `s01` records that no issue was open), no issue is open, and `python3 scripts/spec_sync.py check` passes.
- The container record `plans/archive/role-pilot/records/container-audit.md` and the owner record `plans/archive/role-pilot/records/audit.md` are complete.

## Out of scope

- Each item of decision D-8 in `plans/archive/role-pilot/reference/decisions.md`: real connections to other systems, authentication, a customer portal, servicing, the general ledger, a pricing engine, and the regimes that the specification set aside.
- A change to the specification that the issue files and the decisions do not support. The steps write issue files; step `s01-spec-revision-3` applies them by the rule of direction (the specification leads the code), and step `s02-gist-sync-3` copies the result to the gist. An issue that needs the owner stays deferred for the owner.
- The questions for the owner that are open from the system test (O1 to O4). They stay issue files.
- The publication of the container image. The owner publishes it after the plan is merged.

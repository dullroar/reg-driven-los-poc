# Goal: build the regulation-driven loan origination proof of concept

## Ralph loop prompt

Use this prompt for each loop iteration. It has no chat history, so keep it complete.

> You work on plan `los-poc` in this repository. Read `AGENTS.md`, then `plans/los-poc/goal.md`, `plans/los-poc/plan.md` and `plans/los-poc/architecture.md`.
> Open the step file you were given. Read its "Resume notes" and the worktree history. Work only in the worktree you were given, on its branch.
> Do only that step. Change only the files in `touches`.
> The specification is `docs/spec/regulation-driven-loan-origination-requirements.md`. Read only the sections that your step names. The specification decides what the code must do. `architecture.md` decides how the code is built.
> The tools of this plan are repository scripts that you run with `python3`: `python3 scripts/dev.py test`, `python3 scripts/dev.py fmt`, `python3 scripts/dev.py lint`, `python3 scripts/trace.py require <ID>`. Do not call `uv`, `pip` or `pytest` directly. Do not change `pyproject.toml` or `uv.lock`.
> The product must work with no screens. Each thing that a client can do is an operation in `src/los/operations/`; the API and the screens call operations and nothing else (`architecture.md` section 13). Do not go around that rule to make a page work.
> If the worktree already holds files for this step (an earlier attempt, or a draft that a script imported), do not trust them. Read them against the specification, keep what is correct, and repair or replace the rest.
> If the specification is wrong, silent or unclear, do not guess silently. Write a specification issue file as `architecture.md` section 15 says, build the more restrictive reading, and continue.
> Run `python3 scripts/dev.py fmt`, then the `gate` command from the repository root. If the gate fails, find the cause and fix it. Do not weaken, skip or delete the gate or a test that the specification supports.
> When the gate passes, write the command, the result, the date and the decisions that later steps need under "Record" in the step file, and commit.
> If you cannot finish, write what remains under "Resume notes" in the step file, and commit.
> If you are blocked, or a tool that the step needs is refused, write the failed check and the necessary decision under "Resume notes". Do not guess.
> Never write secrets, personal data or personal paths in any file. Write code comments and documents in Simplified Technical English.
> Leave pushing, the gist and publication to the owner.

## Goal

A person starts one command and uses a small loan origination system in a browser. A program can use the same system with no browser: each thing that a screen can do is one call of a JSON API over HTTP. The system is built from the specification in `docs/spec/`: it collects facts with their source, derives each regulatory classification with a rule, computes each deadline, stops at each gate, renders each notice and keeps the records that the specification names. Each rule, deadline, gate, notice, control and acceptance test of Part II of the specification has code and a test that names it, or a recorded reason why this proof of concept does not build it. The demonstration data loads from CSV files into SQLite. The specification in the repository and the public gist are equal, and they include what this plan learned.

## Done when

- `python3 scripts/dev.py check` passes: lint and all tests.
- `python3 scripts/trace.py coverage --strict` and `python3 scripts/trace.py reqs --strict` pass: no ID is `missing`.
- The 22 acceptance tests of specification §11 and the 7 control tests of §10 pass as tests in `tests/acceptance/` and `tests/controls/`.
- `python3 scripts/dev.py los init-db`, `python3 scripts/dev.py los load` and `python3 scripts/dev.py los serve` give a working application with the demonstration scenarios of `docs/demo-script.md`.
- `python3 scripts/check_api_parity.py --docs` passes: the screens reach the product only through operations, each operation is an API route with a test that uses no screen, and `docs/api.md` lists each operation. The test `tests/api/test_headless_scenario.py` takes one loan from first contact to booking with API calls alone.
- `python3 scripts/check_issues.py --closed` passes: each specification issue is applied, rejected or deferred with a reason.
- `python3 scripts/spec_sync.py check` passes: the specification was copied to the gist after its last change.
- The operator records in `plans/los-poc/records/` are approved.

## Out of scope

- Production qualities: real authentication (for the screens and for the API), encryption, document storage, interfaces to a core system, performance.
- Legal review. A lawyer and a compliance officer have not reviewed the specification or the institution decisions. `docs/institution/decisions.md` says so on its first line.
- The full content of the Loan Estimate and the Closing Disclosure (N-08), the CECL and Call Report data dictionaries (OI-11) and FATCA processing. These stay at the level that the specification gives them. They are recorded in `docs/spec/deferred.csv`.
- A batch provider other than Anthropic. Cross-vendor work in this plan is the review triage by a second agent.
- Publication of the repository, a release, or an image in a registry.

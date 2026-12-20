# Goal: sample-loan

## Ralph loop prompt

Use this prompt for each loop iteration. It has no chat history, so keep it complete.

> You work on plan `sample-loan` in this repository. Read `AGENTS.md`, then `plans/sample-loan/goal.md`, `plan.md` and `reference/design.md`.
> Open the step file you were given. Read its "Record" and "Resume notes" and the history of the branch. Work only in the worktree you were given, on its branch.
> Do only that step. Change only the files in `touches`.
> The sample loan is fictional. Its facts come from `reference/design.md`. Do not invent a different borrower, amount, rate or property.
> The product must work with no screens. Do not add a rule to a screen. This plan adds data, a walk, images and documents. If a step seems to need a change in `src/los/`, stop and write the reason under "Resume notes".
> Run each tool through `python3 scripts/dev.py`. Do not call `uv`, `pip` or `pytest` directly. Do not change `pyproject.toml`, `uv.lock`, a script in `scripts/`, a workflow or `controls.toml`.
> Do not make an image by hand. `tools/capture_screens.py` makes each image.
> Run the `gate` command. If it fails, find the cause and fix it. Do not weaken or delete the gate.
> When the gate passes, set `status: done` and write `evidence` (command, result, date). Write the decisions that later steps need under "Record". Commit.
> If you cannot finish, keep `status: in_progress`, write what remains under "Resume notes" in the step file, and commit.
> If you are blocked, set `status: blocked` and write the reason. Do not guess.
> Commit after each part of the work that passes its own check, so that another agent can continue.
> Never write secrets or personal data in any file. Write in Simplified Technical English. Do not push.

## Goal

The loan of the sample narrative of the Compliance repository (`sample_loan_narrative.md`: John and Mary Smith, 425000.00 for a farm with a home) is one application of the demonstration portfolio. Each start of the demonstration has it, also in the Docker image. The application is in the closing stage on the demonstration date, so each job role has work or records to show. The page `SAMPLE_LOAN.md` in the root of the repository describes the loan, links to the narrative and shows screens of the loan for each job role. Each job aid shows the sample loan on the main screens of its role. The loan is the example loan for documents and demonstrations.

## Done when

- `python3 scripts/dev.py test tests/demo/test_sample_loan.py` passes: a new demonstration database holds application `A-2026-0002` with the facts of `reference/design.md`.
- `python3 scripts/dev.py run -- python tools/capture_screens.py --check` passes, and the walk `sample-loan` passes in a browser.
- `SAMPLE_LOAN.md` is in the root. It links to the narrative. Each image that it names exists.
- Each job aid has a part that shows the sample loan, with images of the walk `sample-loan`.
- The numbers of the other demonstration applications did not change.
- `python3 scripts/dev.py check` and `python3 scripts/check_context.py` pass.
- The record `records/docker.md` shows that a container of `Dockerfile.demo` serves the application.

## Out of scope

- A change of a rule, an operation or a screen.
- A change of the narrative or of the case file in the Compliance repository.
- The paired independent review of the sample loan.
- A push or a pull request. The owner does these.

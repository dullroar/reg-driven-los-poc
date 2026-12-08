---
id: r01-container-files
status: pending
depends_on: [v02-sync-and-walk]
touches:
  - Dockerfile.demo
  - .dockerignore
  - src/los/operations/spec.py
  - src/los/web/routes/home.py
  - tests/test_container_context.py
  - tests/web/test_healthz.py
  - tests/tools/test_container_files.py
  - plans/role-pilot/records/container-files.md
  - data/reference/system_tables.d/r01-container-files.csv
  - tests/api/operation_roles.d/r01-container-files.csv
lane: none
gate: python3 scripts/dev.py test tests/test_container_context.py tests/web/test_healthz.py && python3 scripts/dev.py run -- python tools/capture_screens.py --check && python3 scripts/check_context.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: ""
claimed_at: ""
evidence: ""
---
# Put in the demonstration image each file that the product reads at run time

## Why

The container audit (step `v03-container-audit`) built `Dockerfile.demo` and ran the job aid walks against the container. Four walks failed: loan officer, customer service representative, credit analyst and examiner. In the container, `/trace/AR-16` gives "Error 404: the specification files are not in this installation", and each rule on the page of determinations has the title "Not found". Rule titles, event labels and notice names are also absent on other pages.

The cause: `src/los/operations/spec.py` loads `scripts/trace.py` as a module (`TRACE_SCRIPT = ROOT / "scripts" / "trace.py"`), and `scripts/trace.py` reads markers under `tests/`. `.dockerignore` excludes `scripts` and `tests`, so the image has neither. The walks pass on a local database, so no gate saw it. The health check said `healthy`.

## Read first

- `Dockerfile.demo`, `.dockerignore`.
- `src/los/operations/spec.py`, `src/los/operations/spec_text.py`, `scripts/trace.py` (what it reads: `ROOT/docs/spec/...`, `ROOT/src`, `ROOT/tests`).
- `src/los/web/routes/home.py` (the route `/healthz`).
- Each module under `src/los` that reads a file by a path from the repository root (`grep -rn "parents\[" src/los`).

## Change

1. Write `tests/test_container_context.py` first. It reads `Dockerfile.demo` and `.dockerignore` and fails when a file or folder that the product reads at run time is not in the image: `scripts/trace.py`, what `scripts/trace.py` reads, `docs/spec/`, `docs/institution/`, `data/`. Find the list from the code (the `parents[...]` paths and `trace.py`), not from memory. Show that it fails now.
2. Change `Dockerfile.demo` and `.dockerignore` so that the image has each of these files. `tests/` is 2 MB of text; the page of a requirement shows its tests, so the image keeps them as text. Do not install test dependencies in the image. Keep the image small: do not copy other folders that the product does not read.
3. Make the health check honest. Write `tests/web/test_healthz.py` first: `/healthz` fails (not 200) when the trace module or the specification file cannot load. Then change `/healthz` so that it checks them. A container with missing files must not say `healthy`.
4. A rule title must never be the text "Not found" because a file is absent. If `spec.py` gives that text for an absent module, make it raise a clear error instead, with a test. Do not change what the page shows when the files are there.
5. Write `plans/role-pilot/records/container-files.md`: the files that the image now has, and why.

You cannot run `docker`. The orchestrator builds the image and runs the walks against it after this step.

## Do not change

- The product behavior when the files are present. A check, to make it pass. Files outside `touches`. The `gate` command.

## Done when

- The two new tests fail before the change and pass after it.
- The gate passes.

## Record

The step is not done. See "Resume notes".

Decisions of this step:

- `.dockerignore` keeps the line `tests` and adds `!tests/**/*.py`. The image gets only the Python text of the tests. It gets one script, `scripts/trace.py`.
- `/healthz` calls the function `installation_problem` of `los.operations.spec`. It is not a new operation, because a new operation needs files outside `touches` (an API test, `docs/api.md`, `docs/openapi.json`). `/api/v1/health` does not make this check.
- `names.resolve` raises `SpecificationFilesMissing` when a file is absent. A page that shows a rule title then fails with a server error. The trace operations still give 404.

## Resume notes

Orchestrator decision (2026-12-08): the gate now runs the two tests with `python3 scripts/dev.py test`. `tests/tools/test_container_files.py` is in `touches`: in `test_image_copies_no_other_folder`, add `tests/` to the folders that the image may copy, because the product reads it at run time (this step). Change nothing else of that file; it must still refuse each other folder.

Blocked on one file outside `touches` (2026-12-08). The code of this step is complete and committed.

**The conflict.** This step puts `tests/` in the image. The older test `test_image_copies_no_other_folder` in `tests/tools/test_container_files.py` permits only `data/`, `docs/` and `src/`. The step did not change that test and did not write the `COPY` line in a form that hides the folder from it.

**Results.**

- `python3 scripts/dev.py check`: lint passes. 3138 tests pass, 1 fails: `tests/tools/test_container_files.py::test_image_copies_no_other_folder` (`tests/` is the extra item). The run takes 16 minutes.
- `python3 scripts/dev.py run -- python tools/capture_screens.py --check`: 0 problems.
- `python3 scripts/check_context.py` and `python3 scripts/check_api_parity.py --docs`: pass.
- The first command of the gate, `python3 -m pytest ...`, did not run in the shell of the worker: `No module named pytest`. The `python3` of that shell is the virtual environment of a different project. The two new tests were run with `python3 scripts/dev.py test`. They failed before the change. They pass after it.

**Necessary decisions (orchestrator or owner).**

1. Add `tests/tools/test_container_files.py` to `touches`. In `test_image_copies_no_other_folder`, expect `["data/", "docs/", "src/", "tests/"]`. No other change to that file is necessary.
2. Make sure that `python3 -m pytest` works where the driver runs the gate. If it does not, change the first command of the gate to `python3 scripts/dev.py test tests/test_container_context.py tests/web/test_healthz.py`.

If the driver starts this step again from the plan head, take the commit of this branch first.

**After this step.** Build the image and run the walks against it. No worker built the image.

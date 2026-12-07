---
id: g05-capture-tool
status: pending
depends_on: [h03-demo-command, a01-setup, t02-ste-check]
touches:
  - tools/capture_screens.py
  - docs/job-aids/README.md
  - docs/job-aids/walks/sample.json
  - docs/job-aids/images/sample/01-start.png
  - tests/tools/test_capture_screens.py
  - data/reference/system_tables.d/g05-capture-tool.csv
  - tests/api/operation_roles.d/g05-capture-tool.csv
lane: none
gate: python3 scripts/dev.py test tests/tools && python3 scripts/dev.py run -- python tools/capture_screens.py --walk sample && python3 scripts/dev.py run -- python tools/capture_screens.py --check && test -s docs/job-aids/images/sample/01-start.png && python3 scripts/check_context.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: ""
claimed_at: ""
evidence: ""
---
# Write the tool that runs a job aid walk in a browser and stores the screen images

## The finding (F-25, medium)

Read `plans/role-pilot/reference/findings.md`, row F-25. No test drives the screens in a browser. The job aids need one image for each main screen. An image that a person makes by hand is stale after the next change, and nothing proves that the steps of a job aid still work.

This tool does both things: it runs the steps of a job aid in a real browser, and it stores the images. A walk that fails is a job aid that is not true.

## Read first

- `plans/role-pilot/reference/screen-standard.md`, part 6.
- The record of step `h03-demo-command` (`los demo --prepare-only`) and of step `h01-start-page` (the start page).
- `tools/batch_wave.py` for the form of a tool. The package `playwright` is in the dependency group `shots` (step `a01-setup`).

## Change

- Write `tools/capture_screens.py`. Run it with `python3 scripts/dev.py run -- python tools/capture_screens.py`.
- A walk is a file `docs/job-aids/walks/<name>.json`: a list of tasks. A task has a title and a list of actions. The actions are:
  - `start_as`: choose a role or a user on the start page;
  - `open`: go to an address, or to the application with a given application number;
  - `click`: click the link or the button with a visible text;
  - `fill`, `select`, `check`: set the field with a visible label;
  - `expect`: the page holds a text;
  - `expect_not`: the page does not hold a text;
  - `shot`: store an image with a name and a caption.
- Find each thing by the text that a person sees, not by a CSS path. Thus a walk reads like the job aid.
- For a walk, the tool makes a new demonstration database in a temporary folder (`los demo --prepare-only`), starts the server on a free port of `127.0.0.1`, runs the tasks in order in Chromium with no window, and stops the server. The window is 1280 pixels wide. An image is the whole page, as PNG, in `docs/job-aids/images/<walk>/<nn>-<name>.png (one folder for each walk)`.
- When an action fails, the tool stops the walk, prints the task, the action, the address and the visible text of the page, stores an image of the failure in the temporary folder, and ends with the exit code 1.
- Options: `--walk NAME` (one walk), `--all` (each walk), `--url ADDRESS` (use a server that runs, for the container audit; then the tool makes no database), `--check`.
- `--check` starts no browser. It fails when: a walk file is not valid; a job aid `docs/job-aids/Job Aid-*.md` names an image that no walk makes; a walk makes an image that no job aid names; an image file of a walk does not exist; a job aid has no walk. The walk `sample` is free of the job aid rules.
- Write `docs/job-aids/README.md`: what a job aid is, the form of a walk file with one example, how to run a walk, and what to do when a walk fails. It passes `python3 scripts/check_ste.py`.
- Write the walk `sample`: open the start page and store one image. It proves the tool.
- Write tests of the parts that need no browser: the reader of a walk file, each rule of `--check`, the image names.
- If the sandbox refuses to start the browser or to open a port, write the error under "Resume notes" and set the status `blocked`. The orchestrator then runs the gate from its session. Do not change the tool to go around the browser.

## Do not change

- `pyproject.toml` and `uv.lock`. Files outside `touches`. The `gate` command.

## Done when

- The walk `sample` runs and stores its image.
- The gate passes.

## Record

(none yet)

## Resume notes

(none)

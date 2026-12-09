---
id: h04-container
status: done
depends_on: [h03-demo-command]
touches:
  - Dockerfile.demo
  - .dockerignore
  - launch
  - .github/workflows/image.yml
  - docs/run-with-docker.md
  - tests/tools/test_container_files.py
  - data/reference/system_tables.d/h04-container.csv
  - tests/api/operation_roles.d/h04-container.csv
lane: none
gate: python3 scripts/dev.py test tests/tools && python3 scripts/check_ste.py docs/run-with-docker.md && python3 scripts/check_terms.py docs/run-with-docker.md && python3 scripts/check_ci.py && python3 scripts/check_context.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-08T09:59:26Z"
evidence: gate passed 2026-12-08 (driver-verified)
---
# Add the container image of the demonstration and the launchers for a tester

## Why

The owner wants a tester who is not technical to install Docker, start one thing and see the start screen. All the rest must happen with no command.

A loop agent cannot run `docker`. This step writes the files and tests them as text. Step `v03-container-audit` builds and runs the image.

## Read first

- `plans/archive/role-pilot/reference/decisions.md`, D-7.
- The record of step `h03-demo-command` (`los demo`).
- `Dockerfile` (the development image: keep it), `.github/workflows/test.yml` (how the workflow installs `uv` and pins each action by a commit), `scripts/check_ci.py`.
- `pyproject.toml`: the dependency groups. The image needs the product only: no `dev`, `batch` or `shots` group.

## Change

- Write the tests first: they read the files as text.
- **`Dockerfile.demo`.** A small Python 3.12 base image. Install the locked dependencies of the product with `uv`, with no development group. Copy `src/`, `data/` and `docs/job-aids/`. Run as a user that is not root. `ENV LOS_DB=/data/los.sqlite3` and `LOS_DOCS_DIR` for the job aids. `VOLUME /data`. `EXPOSE 8000`. A `HEALTHCHECK` that reads `/healthz` with Python (the image has no `curl`). The command is `los demo --host 0.0.0.0 --port 8000`. Inside a container the product must listen on each interface; the launcher limits the port to the computer of the tester.
- **`.dockerignore`.** Keep the image small: no `.git`, `.venv`, `var`, `tests`, `plans`, `test-cases`.
- **Launchers in `launch/`**, one set for each system: `Start LOS Demo.cmd` (Windows), `Start LOS Demo.command` (macOS), `start-los-demo.sh` (Linux). Each one:
  1. checks that Docker runs, and if not, says in two plain sentences to start Docker Desktop and to try again;
  2. gets the image `ghcr.io/dullroar/reg-driven-los-poc:latest`;
  3. starts a container with the name `los-demo`, the port `127.0.0.1:8000:8000` and the named volume `los-demo-data` at `/data`; if the container exists, it starts that one;
  4. waits until `http://localhost:8000/healthz` answers, for 120 seconds at most, and shows a line of progress;
  5. opens `http://localhost:8000/start` in the browser of the tester;
  6. says how to stop.
- Add `Stop LOS Demo` and `Reset LOS Demo` in the same three forms. Reset asks "Delete all demonstration work and start again? (y/n)" before it removes the container and the volume.
- A launcher takes an optional role as its first argument and then opens `/start/<role>`. A launcher uses no tool that a new computer does not have. The variable `LOS_DEMO_IMAGE` replaces the image name, so that a person can test an image that is built on the same computer.
- **`.github/workflows/image.yml`.** On a tag `v*` and on a manual start: build `Dockerfile.demo`, start the container, wait for `/healthz`, read `/start`, then push the image to `ghcr.io` with the tag and `latest`. Use `docker` commands and the checkout action with the same commit pin as `test.yml`. Use no other action. Permissions: `contents: read`, `packages: write`. Nothing in this step starts the workflow.
- **`docs/run-with-docker.md`** for a tester: install Docker Desktop (one link to the Docker site), get the launcher for your system, start it, choose your role. Then: how to stop, how to start again with clean data, what to do when the page does not open. Numbered steps, one act in each. Say that the data is fictional and that the product has no password, so it must stay on the tester's own computer. The document passes `python3 scripts/check_ste.py` and `python3 scripts/check_terms.py`.

## Do not change

- `Dockerfile` and `.github/workflows/test.yml`. `docs/README.md` and `README.md` (step `g06-reader-documents`). Files outside `touches`. The `gate` command.

## Done when

- The tests prove, from the text of the files: the user that is not root, the health check, the volume, the port limit `127.0.0.1` in each launcher, the same image name in each file, and no action in the workflow but the checkout.
- The gate passes.

## Record

Date: 2026-12-08.

Gate: `python3 scripts/dev.py test tests/tools && python3 scripts/check_ste.py docs/run-with-docker.md && python3 scripts/check_terms.py docs/run-with-docker.md && python3 scripts/check_ci.py && python3 scripts/check_context.py && python3 scripts/dev.py check`. Result: passed. The parts ran as separate commands. `dev.py check` gave 2988 passed in 22 minutes. An earlier run was stopped by a time limit of one hour at 86%, with no failure.

Not proven here: no person or agent built or ran the image, and no launcher ran. The tests read the files as text. `bash -n` checks the syntax of the shell launchers. Nothing checks the syntax of the `.cmd` files. The workflow never ran.

Decisions and facts that later steps need:

- The image copies all of `docs/`, not only `docs/job-aids/`. The product also reads the specification and the institution decisions from `docs/`. The build also works while `docs/job-aids/` does not exist.
- The image does not hold `scripts/` or `tests/`. Thus the two traceability pages (`/trace` and one ID) give "not found" in the container. The pages of the specification and of the decisions work. Step `v03-container-audit`: check if a job aid uses a traceability page. If it does, the owner must decide. To copy `scripts/trace.py` with no tests would show each ID as "missing: tests".
- The image build does not run `los demo`, so the image holds no session key. The first start makes the database (about 5 seconds on the computer of this step).
- The `.cmd` files have no label and no `goto`. Thus they do not need CRLF line ends.
- A start launcher uses the container `los-demo` when it exists, and does not get a new image then. A reset removes the container and the volume, then starts again.
- The launchers open `http://localhost:8000/start`. The port is open on `127.0.0.1` only. The document gives `127.0.0.1` as the second address.
- This step added no table and no operation, so it added no CSV file.

For the owner, before a tester uses the image:

- The workflow builds for one processor type (`amd64`). On a Mac with an Apple processor, Docker must emulate it. Nobody tested this yet. A build for two types needs another action or more setup.
- A new package on `ghcr.io` is usually private. Make it public after the first publication.
- The document tells a tester to download the ZIP from the project page. The project page must be open to the tester.
- `docs/README.md` and `README.md` do not link to `docs/run-with-docker.md` yet (step `g06-reader-documents`).

## Resume notes

(none)

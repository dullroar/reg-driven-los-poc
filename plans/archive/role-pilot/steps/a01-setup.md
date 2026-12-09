---
id: a01-setup
status: done
depends_on: []
touches:
  - pyproject.toml
  - uv.lock
  - src/los/web/static/vendor/swagger-ui
  - plans/archive/role-pilot/reference/hmda-lar-fields.md
  - plans/archive/role-pilot/records/setup.md
  - .secret-guard-allow
lane: none
gate: python3 scripts/dev.py run -- python -c "import playwright" && test -s src/los/web/static/vendor/swagger-ui/swagger-ui-bundle.js && test -s src/los/web/static/vendor/swagger-ui/swagger-ui.css && test -s plans/archive/role-pilot/reference/hmda-lar-fields.md && grep -q "^done-on:.20" plans/archive/role-pilot/records/setup.md
agent: operator
claimed_by: operator
claimed_at: "2026-12-07T19:10:42Z"
evidence: gate passed 2026-12-07 (operator step, driver-verified)
---
# Operator: add the browser tool, the Swagger files and the HMDA field list

## Why an operator

A loop agent cannot change `pyproject.toml` or `uv.lock`, and cannot get files from the network. The orchestrator session or the owner does this step. Three later steps need it: `g01-openapi`, `g05-capture-tool` and `e05-hmda-lar-file`. The other steps run while this step is open.

## What the operator does

1. **The browser tool.** Add a dependency group `shots` with `playwright` to `pyproject.toml`, and add `shots` to `default-groups`. Run `uv lock`, then `python3 scripts/dev.py sync`. Install the browser on this computer: `python3 scripts/dev.py run -- python -m playwright install chromium`. The CI workflow does not install a browser. No test of `python3 scripts/dev.py check` starts a browser.
2. **The Swagger files.** Get the release files of `swagger-ui-dist` (license Apache-2.0) from its public release. Copy `swagger-ui-bundle.js`, `swagger-ui.css` and `LICENSE` into `src/los/web/static/vendor/swagger-ui/`. Add a file `VERSION.txt` there with the version and the address of the release. The product must load no file from another host.
3. **The HMDA field list.** Read the current "Filing Instructions Guide for HMDA data" of the FFIEC (`https://ffiec.cfpb.gov/documentation/`). Write `plans/archive/role-pilot/reference/hmda-lar-fields.md`: the source address, the date, and one table row for each data field of the loan/application register in file order (number, name, type, the valid codes). Add the fields of the transmittal sheet. Copy the facts with care. Do not write a field from memory.
4. Run `python3 scripts/dev.py check` and `python3 scripts/check_context.py`.
5. Write `plans/archive/role-pilot/records/setup.md` with a line `done-on: <date>`, the version of each thing that you added and the source of the field list. Do not write a personal name.

## Done when

- The gate passes.

## Record

(none yet)

## Resume notes

(none)

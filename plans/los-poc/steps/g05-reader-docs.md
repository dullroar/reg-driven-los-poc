---
id: g05-reader-docs
status: done
depends_on: [g04-walkthrough, d04-web-compliance-panels, d05-web-decision-closing, d06-web-admin, h09-headless-scenario, g05a-load-discover]
touches:
  - README.md
  - docs/README.md
  - docs/architecture.md
  - docs/extending.md
  - docs/demo-script.md
  - docs/batch-waves.md
  - docs/traceability.md
  - docs/api.md
lane: none
gate: python3 scripts/check_docs.py reader && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py check && python3 scripts/check_context.py
claimed_by: claude sonnet
claimed_at: "2026-12-05T01:53:31Z"
evidence: gate passed 2026-12-05 (driver-verified)
---

# Write the reader documents: README, architecture, how to extend, demonstration script, document index

The documents that a person reads first. They must be true: each command in them was run, each path exists.

## Read first

- `plans/los-poc/architecture.md` (the design that the steps followed) and the code as it is now.
- `docs/institution/decisions.md`, `docs/spec/README.md`, `docs/walkthrough/README.md`.
- `scripts/check_docs.py` (the docstring).

## Change

- `README.md`: what the project is in three sentences (a proof of concept of a loan origination system for a Farm Credit direct lender, built from one specification that comes from the regulations; teaching material and a starting point; not a product and not legal advice); a quick start that works on a clean clone (`uv sync`, `uv run los init-db`, `uv run los load`, `uv run los serve`, the address, which user to choose); a short section on use with no screens (`uv run los serve-api`, one call with `curl`, one call with `uv run los api call`, and a link to `docs/api.md`); the test commands; a map of the repository; where to read next; the license.
- `docs/architecture.md`: the design as built, for a human reader: the layers with one paragraph each, the fact pattern, the catalog, the plug-in by decorator, the operations as the one way in for the API and the screens, the request path of one act (the same act from a screen and from an API client), and a diagram of the layers as a Mermaid block. Take the content from `plans/los-poc/architecture.md` and correct it where the code differs. It must not link to the `plans/` folder (a finished plan moves to an archive).
- `docs/extending.md`: for a team that builds a real system on this base: what to replace first (authentication and roles: the cookie and the header `X-LOS-User` are claims and not proof; encryption of tax IDs, document storage, a real database, the Loan Estimate and Closing Disclosure forms, the HMDA code mapping, a portfolio query for the lending limit, the CECL and reporting requirements in `docs/spec/deferred.csv`), and for each one where the seam is in the code. Then the recipes: add an attribute, add a rule, add a deadline, add a notice, add a gate, add an operation (and so an API route), add a screen, change a parameter.
- `docs/api.md`: the product with no screens. What an operation is and why the screens can not do more than the API (the three rules and `python3 scripts/check_api_parity.py`); how to serve the API alone (`los serve-api`) and how to call one operation with no server (`los api call`); the acting user in the header and that it is not authentication; how values travel (money, rates and ratios as text, never a JSON number with a fraction; dates as ISO text; `Tri` as `Y`, `N`, `Unknown`); the table of results and errors with one real answer of a blocked gate; the example client `examples/headless_client.py`; then the table of operations: the output of `python3 scripts/check_api_parity.py table`, written with the Write tool from the command output, not by hand.
- `docs/demo-script.md`: a script for a 20-minute demonstration with the seed scenarios: for each stop, the user to sign in as, the page, what to click, and what to point at. Use the demonstration clock. Follow the script yourself with the test client or the command line where you can, and correct it.
- `docs/batch-waves.md`: how the batch tool works and what it cost in this plan: read `plans/los-poc/drafts/*/record.json` and report, for each wave, the units drafted, the units that passed their gate with no agent (from the `Record` sections of the step files), and the cost. Say plainly if a wave did not run.
- `docs/README.md`: one line for each document in `docs/` (not for the issue files: one line for the folder).
- `docs/traceability.md`: write it again from `python3 scripts/trace.py matrix`, because the review steps changed code.

## Do not change

- All code.
- `scripts/check_docs.py`.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- Each command of the quick start was run in this worktree (through `python3 scripts/dev.py run -- ...` or `python3 scripts/dev.py los ...`) and worked.
- `python3 scripts/check_docs.py reader` passes.
- The gate passes.

## Record

Gate: `python3 scripts/check_docs.py reader && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py check && python3 scripts/check_context.py`. Result: pass (1799 tests passed), 2026-12-04. Work restored from tag `keep/g05-reader-docs`. The "Known problem" paragraph is removed from `README.md`. `los init-db` and `los load` ran on a temporary database and worked.

## Resume notes

Reopened by the orchestrator on 2026-12-04. Both of your findings were right. (1) The orchestrator changed the fence of the two indented excerpts (`01-fact-pattern.md` and `06-restricted-data.md`) to `text` on the plan branch; the format check and `check_docs.py walkthrough` pass. (2) Step `g05a-load-discover` fixed `los load`: it now runs the discovery, so `event_type`, `delegation` and APOR have rows. Remove the "Known problem" paragraph from `README.md` and any note about it in the other pages. Your work is on the tag `keep/g05-reader-docs`. Restore it: `git checkout keep/g05-reader-docs -- README.md docs` (then `git checkout HEAD -- docs/walkthrough docs/spec` so that only paths in `touches` change), then run the gate.

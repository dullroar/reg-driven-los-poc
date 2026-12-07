---
id: g06-ci
status: done
depends_on: [e08-traceability]
touches:
  - .github/workflows/test.yml
lane: none
gate: python3 scripts/check_ci.py && python3 scripts/check_context.py
claimed_by: claude sonnet
claimed_at: "2026-12-04T23:24:39Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Add the specification checks to continuous integration

The workflow `test.yml` already runs the linter and the tests. This step adds the checks that keep the code and the specification together.

## Read first

- `.github/workflows/test.yml` as it is.
- `scripts/check_ci.py` (the docstring).
- `AGENTS.md`: the rule on controls.

## Change

- Add steps to the job, after the tests, each with a plain name: `python3 scripts/check_catalog.py`, `python3 scripts/check_parameters.py`, `python3 scripts/check_rule_reads.py`, `python3 scripts/check_issues.py`, `python3 scripts/trace.py coverage --strict`, `python3 scripts/trace.py reqs --strict`, `python3 scripts/check_api_parity.py`, and a smoke run: `uv run los init-db --db var/ci.sqlite3` and `uv run los load --db var/ci.sqlite3`.
- Keep the steps that are there. Do not change `context.yml`. Do not add a secret, a deployment or a write permission. Keep `permissions: contents: read`.
- Do not add `python3 scripts/spec_sync.py check` if it is already there; if it is not, add it.

## Do not change

- `.github/workflows/context.yml`.
- `scripts/check_ci.py`.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- `python3 scripts/check_ci.py` passes.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes).

## Resume notes

(none)

Done. Gate `python3 scripts/check_ci.py && python3 scripts/check_context.py` passed on 2026-12-04.
The smoke steps call `python3 scripts/dev.py los ...` (the AGENTS.md rule) and not `uv run los`.

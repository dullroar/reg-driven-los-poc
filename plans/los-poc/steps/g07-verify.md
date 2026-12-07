---
id: g07-verify
status: done
depends_on: [g02-gist-sync-2, g05-reader-docs, g06-ci, c21-gist-sync-1, g06a-check-catalog-tables]
touches:
  - plans/los-poc/records/verify.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py --closed && python3 scripts/trace.py coverage --strict && python3 scripts/trace.py reqs --strict && python3 scripts/spec_sync.py check && python3 scripts/check_docs.py walkthrough && python3 scripts/check_docs.py reader && python3 scripts/check_ci.py && python3 scripts/check_api_parity.py --docs && test -s plans/los-poc/records/verify.md && python3 scripts/check_context.py
claimed_by: claude sonnet
claimed_at: "2026-12-05T02:26:58Z"
evidence: gate passed 2026-12-05 (driver-verified)
---

# Verify the whole product and write the verification record

The last agent step. It changes no code. It runs every check of the goal, exercises the product once from a clean database, and writes down what it saw.

## Read first

- `plans/los-poc/goal.md`: the section `Done when`.

## Change

- Run each command of the gate, one at a time, and keep the last lines of each output.
- From a clean database: `python3 scripts/dev.py los init-db --db var/verify.sqlite3`, `python3 scripts/dev.py los load --db var/verify.sqlite3`, `python3 scripts/dev.py los daily --db var/verify.sqlite3 --today 2027-03-02`. Then, with a short Python command through `python3 scripts/dev.py run -- python -c ...`, build the web application on that database with the test client, sign in as a loan officer, and get `/`, `/applications`, one application overview, `/trace` and `/spec`: each must answer 200. Then the product with no screens, on the same database: `python3 scripts/dev.py los api call system.health --db var/verify.sqlite3` and `python3 scripts/dev.py los api call applications.list --user <a loan officer> --db var/verify.sqlite3`: each must print status 200; and the count of operations from `python3 scripts/dev.py los api list`. Delete the database file after.
- Write `plans/los-poc/records/verify.md`: the date; each command with its result; the counts (tests, specification IDs by state, deferred IDs, issues by status, scenarios, operations, and the operations that no screen uses, from the output of `check_api_parity.py`); the cost and result of each batch wave from the record files; each thing that you could not verify, said plainly.
- If a check fails, do not repair it here: this step may change only the record. Write the failure in `Resume notes`, and stop as blocked. The operator sets the step that owns the fault back to `pending`.

## Do not change

- Everything except the record file.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- The record is true: a reader who runs the same commands sees the same results.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes).

## Resume notes

Reopened by the orchestrator on 2026-12-04. Your finding was right, but the cause was the checker, not the catalog: `check_catalog.py` read the entity column of the 3.14 table as attribute names, and a backticked word in a note of the PartyRole row as a code. All 42 pairs of 3.14 are in the catalog. Step `g06a-check-catalog-tables` fixed the checker; `check_catalog.py` reports 0 problems. Run every command of the gate again from the start, including `dev.py check` in the foreground (it takes about 3 minutes) and the clean-database run, then write the record. Your earlier notes are on the tag `keep/g07-verify`.

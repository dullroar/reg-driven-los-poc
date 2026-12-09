---
id: e05-hmda-lar-file
status: done
depends_on: [e04-reports-page, a01-setup]
touches:
  - data/reference/hmda_fig_codes.csv
  - src/los/reports/hmda.py
  - src/los/operations/hmda.py
  - src/los/web/routes/reports.py
  - src/los/web/templates/reports/hmda.html
  - src/los/web/templates/reports/hmda_choose.html
  - docs/regulatory-reporting.md
  - tests/reports/test_hmda_lar.py
  - tests/api/test_hmda_lar.py
  - tests/web/test_reports.py
  - docs/spec/issues/c14-reports-hmda-codes.md
  - docs/spec/issues/e05-hmda-lar-file.md
  - data/reference/system_tables.d/e05-hmda-lar-file.csv
  - tests/api/operation_roles.d/e05-hmda-lar-file.csv
  - src/los/api/openapi.py
lane: none
gate: python3 scripts/dev.py test tests/reports tests/api tests/web && python3 scripts/check_ste.py docs/regulatory-reporting.md && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py && python3 scripts/trace.py coverage --strict && python3 scripts/trace.py reqs --strict && python3 test-cases/run.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-08T13:46:09Z"
evidence: gate passed 2026-12-08 (driver-verified)
---
# Give the HMDA register as a file in the layout of the filing guide, with a list of its gaps

## The finding (F-20, low)

Read `plans/archive/role-pilot/reference/findings.md`, row F-20. The HMDA register is a page only. The register that a lender files is a text file with one line for each row and a fixed order of fields. The codes of the register are the internal codes (issue `c14-reports-hmda-codes.md`).

This step is useful and not necessary (decision D-8).

## Read first

- `plans/archive/role-pilot/reference/hmda-lar-fields.md` (step `a01-setup` wrote it): the fields of the file in order, with the valid codes. This file is the only source of the layout. Do not write a field from memory.
- Specification: requirement 080, AR-08, gate G-08, and the fields that `docs/spec/deferred.csv` defers (106, 107, 110, 111, 113, 114, 116 to 120).
- `src/los/reports/hmda.py`, `src/los/operations/hmda.py`, `docs/spec/issues/c14-reports-hmda-codes.md`.

## Change

- Write the tests first.
- Add `data/reference/hmda_fig_codes.csv`: for each field of the file that the register holds, each internal code with the code of the filing guide. A test fails when an internal code of a register field has no row.
- Write a function that makes the file text for one year: the transmittal sheet line, then one line for each register row of the four quarters, each field in the order of the filing guide, with the separator of the guide.
- A field that the product does not build (the deferred fields) gets no invented value. Leave it empty, and list it in the gap list. The answer of the operation gives the gap list: the field number, the name and the reason from `docs/spec/deferred.csv`.
- Add the operation `hmda.lar_file` (`GET`, roles `compliance` and `examiner`): the file text, the count of lines and the gap list. It refuses a quarter of the year that is not locked, unless the caller gives `draft=true`; a draft file has the word DRAFT in its file name.
- On the screen: the HMDA page lists the quarters that have rows, so that the user does not type a quarter. A link "Download the register file" gives the file with a `Content-Disposition` header. The page shows the gap list and says that a file with gaps cannot be filed.
- Add a part on the file and its gaps to `docs/regulatory-reporting.md`.
- Set `c14-reports-hmda-codes.md` to `applied` with a "Resolution" part if the mapping is complete for the built fields. Write the new issue file for each field where the guide and the specification do not agree.

## Do not change

- The register rows and the lock (G-08). Files outside `touches`. The `gate` command.

## Done when

- A test compares the file of the booked home loan of the test data with the layout of `hmda-lar-fields.md`: the count of fields in each line and the code of each built field.
- The gate passes.

## Record

2026-12-08: the gate passes (exit code 0).

Command: the `gate` command of this file, after `python3 scripts/dev.py fmt`.

Result: the last part, `python3 scripts/dev.py check`, passes with 3056 tests. The run needs more than 10 minutes. The tests of the last part alone need about 15 minutes. Give the command a long time limit.

Change after attempt 1: `src/los/api/openapi.py` has the `QUERY` row for `draft` of `hmda.lar_file`, and a `PATH_PARAMETERS` row for `year`.

This step does not change `docs/openapi.json` or `docs/api.md`. Step `v02-sync-and-walk` makes them current.

Later steps: read "Decisions that later steps need" under "Resume notes". Those decisions are still correct.

## Resume notes

The block below is closed (see "Record"). The text stays as history.

2026-12-08: **Blocked on one file outside `touches`.** The work of the step is complete and committed. One test fails.

Failed check: `tests/api/test_openapi.py::test_each_query_value_that_an_operation_reads_is_in_the_document`.

Cause: the step demands the query `draft=true` on `hmda.lar_file`. Each query value that an operation reads must have a row in `QUERY` of `src/los/api/openapi.py` (memory `api-documents-stay-current`). That file is not in `touches`.

Necessary decision (orchestrator): add `src/los/api/openapi.py` to `touches`. First check that no step that runs in parallel changes that file. Then add this row to `QUERY`:

```python
    "hmda.lar_file": [("draft", False, "`true` makes a draft file when a quarter of the year is not locked.")],
```

Then run the gate again. No other change is expected. Do not remove this worktree and branch without a copy of the commit.

Results on 2026-12-08, with no change to `openapi.py`:

- `check_ste.py`, `check_issues.py`, `check_api_parity.py`, `trace.py coverage --strict`, `trace.py reqs --strict`: pass.
- `python3 test-cases/run.py`: 23 of 23 cases pass.
- `python3 scripts/dev.py check`: lint passes. 3055 tests pass and 1 test fails (the test above). This run holds `tests/reports`, `tests/api` and `tests/web`.

Decisions that later steps need:

- Operations: `hmda.lar_file` (`GET /reports/hmda-file/{year}`) and `hmda.quarters` (`GET /reports/hmda-quarters`), for `compliance` and `examiner`.
- The page `/reports/hmda` has no field to type a quarter. It lists the four quarters of each year that has rows. A year with no row is not on the page. The address `/reports/hmda?quarter=2027Q1` still works.
- The screen says "register data file", not "register file" as the step text says. The check of terms does not allow "file" alone. To use "register file", the owner of `data/reference/terms.csv` must add the exception `+register file`.
- On the screen, a deferred field links to its requirement and does not show the text of `deferred.csv`. That text and two field names of the guide have words that the check of terms does not allow. The operation gives the text of `deferred.csv` and the names of the guide.
- The gap list also holds fields that `deferred.csv` does not list, with a reason of the product.
- Each view of `/reports/hmda` and each download by a Compliance Specialist can add reads to the access log.
- `c14-reports-hmda-codes.md` stays `deferred`: the code mapping is not complete. The new issue `e05-hmda-lar-file.md` is `open`.

### Orchestrator decision, 2026-12-08 (after attempt 1)

Attempts 2 and 3 were stopped by the orchestrator before they did work. `src/los/api/openapi.py` is now in `touches`. Add the one row of `QUERY` that attempt 1 wrote above (the Swagger documents must stay complete; see `memory/api-documents-stay-current.md`). Then run the gate.

On the term "register file": keep "register data file" on the screen. A change of `data/reference/terms.csv` is not for this step.

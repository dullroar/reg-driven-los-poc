---
id: d06-web-admin
status: done
depends_on: [d02-web-forms, h07-api-reports, h08-api-admin]
touches:
  - src/los/web/routes/admin.py
  - src/los/web/routes/reports.py
  - src/los/web/routes/spec.py
  - src/los/web/templates/admin/*
  - src/los/web/templates/reports/*
  - src/los/web/templates/spec/*
  - src/los/web/static/admin.css
  - tests/web/test_admin.py
  - tests/web/test_reports.py
  - tests/web/test_spec_pages.py
  - src/los/operations/extra_d06.py
  - tests/api/test_extra_d06.py
  - docs/spec/issues/d06-web-admin-*.md
lane: none
gate: python3 scripts/dev.py test tests/web/test_admin.py tests/web/test_reports.py tests/web/test_spec_pages.py && python3 scripts/dev.py check && python3 scripts/check_api_parity.py
claimed_by: claude sonnet
claimed_at: "2026-12-04T19:56:10Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Write the compliance and administration screens: restricted data, reports, parameters, clock, specification browser

The screens of the compliance officer and the administrator, and the pages that let a reader walk from a requirement to the code that carries it out.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II sections 1, 3.8, 9, 10 and 12.
- The step files `plans/los-poc/steps/h07-api-reports.md`, `plans/los-poc/steps/h08-api-admin.md`: the operations that this step calls. Their `Record` sections give the shape of each result. `python3 scripts/dev.py los api list` prints all operations.
- `plans/los-poc/architecture.md`: sections 12 and 13.
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- Follow architecture section 13.3: pages rendered on the server, plain HTML forms, post then redirect, no JavaScript framework and no build step. A route reaches the product only through operations: `operate(request, "area.verb", path=..., query=..., body=...)`, with the name as plain text. A module in `src/los/web/` imports from the package `los` only `los.operations`, `los.api` and `los.web`; `python3 scripts/check_api_parity.py` is in the gate and refuses any other import.
- `src/los/web/routes/reports.py` (`NAV` entry `Compliance`, role `compliance`): monitoring information of an application (`monitoring.get`; every view is logged by the store) and the access log (`monitoring.access_log`); the form to record monitoring information when `monitoring.should_request` says so (`monitoring.record`); the HMDA register of a quarter with the validation problems (`hmda.quarter`), a form to document an exclusion (`hmda.document_exclusion`) and the lock button with the blockers of G-08 (`hmda.lock`); the YBS report; the report of overrides and exceptions; the board report; the lineage page `GET /lineage/{determination_id}` (`reports.lineage`); the retention report (records that can be disposed of; nothing is deleted).
- The monitoring page has no role check of its own: it calls `monitoring.get` for each user. For a role other than `compliance` the operation answers 403 and the store has logged the attempt; the page then answers 403. A role check in the route would stop the call before the log.
- `src/los/web/routes/admin.py` (role `administrator`; `NAV` entry `Administration`): parameters: the list with value, mark, source and decision link (`parameters.list`); propose a change (`parameters.propose`); approve it as another user (`parameters.approve`; the same user is refused); the history of a parameter (`parameters.history`). The demonstration clock: show it (`system.about`), set it, advance it by days, clear it (`clock.set`). A button to run the daily job with its summary (`jobs.run_daily`). The delegations table (`parameters.delegations`). The list of users (`users.list`).
- `src/los/web/routes/spec.py` (everybody; `NAV` entry `Specification`): `GET /spec` (`spec.document`: the specification as HTML with anchors at the headings; render the Markdown with `los.web.markdown.to_html`), `GET /trace` (`spec.trace`: the traceability table: each ID with its title, state, and the code and test files as plain paths), `GET /trace/{spec_id}` (`spec.trace_item`: the text of the ID in the specification, the files that carry its marker with the lines around the marker, the data rows with that `spec_id`, the tests), `GET /decisions` (`spec.decisions`: the institution decisions with their sources as links, under a first line that says they are working assumptions for a counsel to review), `GET /operations` (`system.operations`: the table of operations with method, path and roles, under one sentence that says each screen act is one of these API calls).
- Use the classes of `src/los/web/static/los.css`. For a class that the area needs and the file lacks, add `src/los/web/static/<area>.css` and load it in the block `extra_css` of `base.html`.
- Tests: a loan officer gets 403 on the monitoring page and the log has the refused attempt; a compliance user sees the values and the log grows by one; a parameter change by one user alone is refused and with two users takes effect on its date; advance the clock and see the new date in the header; `/trace/AR-03` names `src/los/rules/ar03_reg_z_coverage.py`; `/spec` renders and escapes HTML; `/operations` lists `applications.create`.
- When an outcome is not `ok`, show the same page with `error.message`, each message of `error.fields` at its field, and `error.blockers` as a list with the specification ID of each blocker. Never show a stack trace.
- If a page needs data or an act that no operation gives, do not go around the rule. Add the operation in `src/los/operations/extra_d06.py` (thin, as architecture section 13.1 says) with an API test in `tests/api/test_extra_d06.py` that carries `pytest.mark.operation(...)`, and name it in the record. If the function below the operation is absent too, stop as blocked and say which one.

## Do not change

- `src/los/web/app.py`, `base.html` and `los.css` (unless this step owns them).
- Everything outside `src/los/web/` and `tests/web/`, except the two `extra` files of this step.
- `scripts/check_api_parity.py`.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- From `/trace/AR-03` a reader can reach the rule text, the code path and the test path.
- The gate passes.

## Record

Gate: `python3 scripts/dev.py test tests/web/test_admin.py tests/web/test_reports.py tests/web/test_spec_pages.py && python3 scripts/dev.py check && python3 scripts/check_api_parity.py`. Result: passed on 2026-12-04.

Decisions:

- No new operation was needed. `src/los/operations/extra_d06.py` was not made.
- Routes: `reports.py` (`/reports`, `/reports/hmda/{quarter}`, `/reports/ybs`, `/reports/overrides`, `/reports/board`, `/reports/retention`, `/lineage/{id}`, `/applications/{id}/monitoring`, `.../monitoring/record`, `.../monitoring/access-log`), `admin.py` (`/admin`, `/admin/parameters`, `/admin/delegations`, `/admin/users`, `/admin/clock`, `/admin/jobs/daily`), `spec.py` (`/spec`, `/trace`, `/trace/{id}`, `/decisions`, `/operations`).
- The monitoring page has no role check. The operation answers 403 and the store logs the attempt.
- The clock form sends the offset of the clock now, because `clock.set` needs a time zone in `now`.

## Resume notes

(none)

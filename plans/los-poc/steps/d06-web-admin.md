---
id: d06-web-admin
status: pending
depends_on: [d02-web-forms, c14-reports, c15-retention, c17-services-review]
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
  - docs/spec/issues/d06-web-admin-*.md
lane: none
gate: python3 scripts/dev.py test tests/web/test_admin.py tests/web/test_reports.py tests/web/test_spec_pages.py && python3 scripts/dev.py check
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Write the compliance and administration screens: restricted data, reports, parameters, clock, specification browser

The screens of the compliance officer and the administrator, and the pages that let a reader walk from a requirement to the code that carries it out.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II sections 1, 3.8, 9, 10 and 12.
- `scripts/trace.py` (the functions `spec_ids`, `markers`, `data_markers`): the web page shows the same data; load the script as a module from its path, do not copy its logic.
- `plans/los-poc/architecture.md`: sections 12 and 13.
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- Follow architecture section 13: pages rendered on the server, plain HTML forms, post then redirect, no JavaScript framework and no build step. A route calls services and process functions; it holds no rule and no SQL.
- `src/los/web/routes/reports.py` (role `compliance`; `NAV` entry `Compliance`): monitoring information of an application (through `los.monitoring.read`; every view is logged) and the access log; the form to record monitoring information when `should_request` is true; the HMDA register of a quarter with the validation problems, a form to document an exclusion and the lock button with the blockers of G-08; the YBS report; the report of overrides and exceptions; the lineage page `GET /lineage/{determination_id}`; the retention report (records that can be disposed of; nothing is deleted).
- A role other than `compliance` gets 403 on the monitoring pages, and the attempt is in the access log (call the store, let it refuse and log, then answer 403).
- `src/los/web/routes/admin.py` (role `administrator`; `NAV` entry `Administration`): parameters: the list with value, mark, source and decision link; propose a change; approve it as another user (the same user is refused); the history of a parameter. The demonstration clock: show it, set it, advance it by days, clear it. A button to run the daily job with its summary. The delegations table. The list of users.
- `src/los/web/routes/spec.py` (everybody; `NAV` entry `Specification`): `GET /spec` (the specification as HTML with anchors at the headings), `GET /trace` (the traceability table: each ID with its title, state, and links to the code and test files as plain paths), `GET /trace/{spec_id}` (the text of the ID in the specification, the files that carry its marker with the lines around the marker, the data rows with that `spec_id`, the tests), `GET /decisions` (the institution decisions from `docs/institution/decisions.csv` with their sources as links, under a first line that says they are working assumptions for a counsel to review).
- Use the classes of `src/los/web/static/los.css`. For a class that the area needs and the file lacks, add `src/los/web/static/<area>.css` and load it in the block `extra_css` of `base.html`.
- Tests: a loan officer gets 403 on the monitoring page and the log has the refused attempt; a compliance user sees the values and the log grows by one; a parameter change by one user alone is refused and with two users takes effect on its date; advance the clock and see the new date in the header; `/trace/AR-03` names `src/los/rules/ar03_reg_z_coverage.py`; `/spec` renders and escapes HTML.

## Do not change

- `src/los/web/app.py`, `base.html` and `los.css` (unless this step owns them).
- Everything outside `src/los/web/` and `tests/web/`.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- From `/trace/AR-03` a reader can reach the rule text, the code path and the test path.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes).

## Resume notes

(none)

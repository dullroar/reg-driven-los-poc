---
id: e04-reports-page
status: done
depends_on: [t08-screens-reports-admin, e02-dashboard-screen, e03-compliance-file]
touches:
  - data/reference/regulatory_reports.csv
  - src/los/operations/reports.py
  - src/los/web/templates/reports/index.html
  - src/los/web/routes/reports.py
  - docs/regulatory-reporting.md
  - tests/api/test_reports.py
  - tests/web/test_reports.py
  - tests/web/test_text_reports_admin.py
  - data/reference/system_tables.d/e04-reports-page.csv
  - tests/api/operation_roles.d/e04-reports-page.csv
lane: none
gate: python3 scripts/dev.py test tests/api tests/web && python3 scripts/check_ste.py docs/regulatory-reporting.md && python3 scripts/check_terms.py docs/regulatory-reporting.md && python3 scripts/check_api_parity.py && python3 scripts/check_context.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-08T10:07:18Z"
evidence: gate passed 2026-12-08 (driver-verified)
---
# Arrange the reports by regime and regulator, and write the regulatory reporting document

## Why

The owner asked about the reports to the regulator of each regime. The answer is not the same for each regime. Two regimes have a report that the lender files from origination data: the HMDA register and the report on young, beginning and small farmers. The other regimes have no filed report: an examiner reads the loan files. A reader must see that on one page.

## Read first

- `plans/archive/role-pilot/reference/decisions.md`, D-5 and D-8.
- Specification: requirements 080, 081, 095 to 104 and 216 to 225; section 3.13 (the origination snapshot); IC-4 and IC-6; gate G-08; DL-31 and DL-32.
- `docs/spec/deferred.csv` and the issue files `e08-traceability-call-report-and-reconciliation-out-of-scope.md` and `c14-reports-hmda-codes.md`.
- `data/reference/regimes.csv` (step `e01-regime-status`), `src/los/web/templates/reports/index.html`, `src/los/web/routes/reports.py`, `src/los/operations/reports.py`.

## Change

- Write the tests first.
- Add `data/reference/regulatory_reports.csv` with the columns `regime_id,report,receiver,when_due,citation,built,where`. One row for each regime of `regimes.csv`, and rows for the board report (IC-6) and the retention list. `report` is the name of the filed report, or the words "No filed report. The examiner reads the loan files." `built` is `yes`, `in part` or `no`. `where` is the address of the page, or the reason why the product does not build it. Take each fact from the specification. Do not add a report from memory. Where the specification does not say, write `to verify`.
- Add the operation `reports.catalog` (`GET`): the rows of that file.
- Change the page `/reports`. Its title is "Reports". The first table has one row for each regime: the regime, the receiver, the report, when it is due, and a link. Each regime with no filed report links to the compliance dashboard with the filter of that regime. Below it: the monitoring information, as today.
- Write `docs/regulatory-reporting.md` for a compliance reader: which reports the product makes, for whom, and when; which regimes have no filed report and how an examiner gets the proof (the compliance dashboard and the compliance file); what the product does not make and why (the FCA Call Report needs the general ledger; the HMDA fields that `docs/spec/deferred.csv` lists). The document passes `python3 scripts/check_ste.py` and `python3 scripts/check_terms.py`.

## Do not change

- The reports that exist. `docs/README.md`. Files outside `touches`. The `gate` command.

## Done when

- The page `/reports` shows one row for each regime with its receiver.
- The gate passes.

## Record

Date: 2026-12-08.

Checks and results:

- `python3 scripts/dev.py check`: lint passed, 2934 tests passed. This run includes each test of `tests/api` and `tests/web`. The first command of the gate was not run alone to its end: the first attempt stopped at a time limit of 20 minutes.
- `python3 scripts/check_ste.py docs/regulatory-reporting.md`: 0 problems.
- `python3 scripts/check_terms.py docs/regulatory-reporting.md`: 0 problems.
- `python3 scripts/check_api_parity.py`: 0 problems.
- `python3 scripts/check_context.py`: passed.

Built: `regulatory_reports.csv`, the operation `reports.catalog`, the new page `/reports` and `docs/regulatory-reporting.md`.

Decisions that later steps need:

- The specification names no receiver for the HMDA register and for the young, beginning and small farmer report. The two rows say `to verify`. It gives no date for the second report.
- For a regime with no filed report, `receiver` is the regulator of `regimes.csv`.
- The CSV holds the words of this step: "No filed report. The examiner reads the loan files." The glossary does not allow "files" there on a screen. The page shows "The examiner reads the application records." If the CSV words change, change `NO_FILED_REPORT` in `src/los/web/routes/reports.py` too.
- The two rows with an empty `regime_id` are the board report and the retention list.
- The HMDA row says `in part`. Step `e05-hmda-lar-file` can change the row and the document.
- The step added no table and no operation with roles. Thus it has no file in `system_tables.d` or `operation_roles.d`.
- `docs/api.md`, `docs/openapi.json` and `docs/README.md` do not yet hold the new operation or document.

## Resume notes

One item of "Change" is not complete. It needs files that are not in `touches`.

- Each regime with no filed report links to `/compliance/dashboard?show=all&regime=<regime_id>`. The dashboard page ignores `regime`. The reader sees each regime.
- To complete it, `src/los/web/routes/dashboard.py` must pass `regime` to the operation `regimes.dashboard`, which already accepts it. It must also keep only that regime in the reasons, and keep the value in the two switch links.
- Probable files: `src/los/web/routes/dashboard.py`, `src/los/web/templates/dashboard/index.html`, `tests/web/test_dashboard.py`. Then remove the sentence "It does not yet show one regime alone" from `docs/regulatory-reporting.md`.
- Step `e02-dashboard-screen` said "Do not add other filters". The orchestrator must decide: add these files to `touches`, give the work to step `k01-walk-findings`, or accept the link as it is.

A second point for step `k01-walk-findings` or `j06-aid-examiner`: no screen has a link to the compliance file. A reader must type its address.

The other items of the step are complete. Do not build them again.

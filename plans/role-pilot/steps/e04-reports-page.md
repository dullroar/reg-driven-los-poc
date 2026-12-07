---
id: e04-reports-page
status: pending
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
claimed_by: ""
claimed_at: ""
evidence: ""
---
# Arrange the reports by regime and regulator, and write the regulatory reporting document

## Why

The owner asked about the reports to the regulator of each regime. The answer is not the same for each regime. Two regimes have a report that the lender files from origination data: the HMDA register and the report on young, beginning and small farmers. The other regimes have no filed report: an examiner reads the loan files. A reader must see that on one page.

## Read first

- `plans/role-pilot/reference/decisions.md`, D-5 and D-8.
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

(none yet)

## Resume notes

(none)

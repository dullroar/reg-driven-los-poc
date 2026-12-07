---
id: e03-compliance-file
status: pending
depends_on: [e01-regime-status, t03-screen-helpers]
touches:
  - src/los/reports/compliance_file.py
  - src/los/operations/compliance_file.py
  - src/los/web/routes/compliance_file.py
  - src/los/web/templates/compliance_file
  - src/los/web/static/compliance_file.css
  - tests/reports/test_compliance_file.py
  - tests/api/test_compliance_file.py
  - tests/web/test_compliance_file.py
  - tests/web/test_text_compliance_file.py
  - data/reference/system_tables.d/e03-compliance-file.csv
  - tests/api/operation_roles.d/e03-compliance-file.csv
lane: none
gate: python3 scripts/dev.py test tests/reports tests/api tests/web && python3 scripts/check_api_parity.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: ""
claimed_at: ""
evidence: ""
---
# Show the compliance file of one application: each regime with its proof

## Why

Most regimes have no report that the lender sends to a regulator. The regulator examines loan files. An examiner chooses a loan and asks for the proof: which rules applied, why, which notices went out and when, who decided. The product holds each of these records. This step puts them on one page that a person can print.

## Read first

- `plans/role-pilot/reference/screen-standard.md` and `plans/role-pilot/reference/decisions.md`, D-5.
- The record of step `e01-regime-status`.
- The operations that give the parts: `determinations.list`, the deadline list, `notices.*` (the sent notices), `events.list`, `reports.lineage`, `reports.overrides`, the decision operations.
- `plans/archive/los-poc/architecture.md`, the layers.

## Change

- Write the tests first.
- Write `src/los/reports/compliance_file.py`: a function that gives, for one application, in this order:
  1. The head: the application number, the parties with their roles, each credit request with its amount and purpose, the status, the assigned officer, the date of each main event.
  2. One part for each regime: the mark with its reasons; each determination with its outcome, rationale, citations and the date; each override with who asked and who approved; each legal deadline with the due date, the status and the event that met it; each notice that went out, with the date, the method and a link to the copy.
  3. The decision: the basis (scored or by a person), who decided, under which delegated authority, the reasons, the credit narrative or the sentence that none is on file, each exception and each compensating control.
  4. The people: which user entered the financial facts, ordered the valuation, decided, authorized and released the funds.
  5. The monitoring information: only that it was requested and recorded, and the count of the access log. Never the values.
- Add the operation `compliance_file.get` (`GET /applications/{application_id}/compliance-file`), for each staff role and the examiner. It writes nothing.
- Add the page `/applications/{application_id}/compliance-file`. Each determination links to its lineage page. The page has print styles: no navigation, each regime starts with its mark, a page break is never inside a table row.
- Add a link to the page on the dashboard reasons and on the application page only if those files are in `touches`. They are not: write the address in the record, so that step `k01-walk-findings` or the owner adds the links.
- Add the page to the text test.

## Do not change

- Files outside `touches`. The `gate` command.

## Done when

- A test proves each of the five parts for a booked home loan and for a denied loan.
- A test proves that the page shows no value of the monitoring information.
- The gate passes.

## Record

(none yet)

## Resume notes

(none)

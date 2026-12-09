---
id: t08-screens-reports-admin
status: done
depends_on: [t03-screen-helpers]
touches:
  - src/los/web/templates/reports
  - src/los/web/templates/admin
  - src/los/web/templates/facts
  - src/los/web/templates/spec
  - src/los/web/routes/reports.py
  - src/los/web/routes/admin.py
  - src/los/web/routes/facts.py
  - src/los/web/routes/spec.py
  - src/los/web/static/admin.css
  - tests/web/test_reports.py
  - tests/web/test_admin.py
  - tests/web/test_spec_pages.py
  - tests/web/test_text_reports_admin.py
  - data/reference/system_tables.d/t08-screens-reports-admin.csv
  - tests/api/operation_roles.d/t08-screens-reports-admin.csv
lane: none
gate: python3 scripts/dev.py test tests/web tests/api && python3 scripts/check_terms.py src/los/web/templates/reports src/los/web/templates/admin src/los/web/templates/facts && python3 scripts/check_api_parity.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-08T08:11:25Z"
evidence: gate passed 2026-12-08 (driver-verified)
---
# Apply the screen standard to the report, administration, fact and specification screens

## The findings (F-07, F-11, F-12, F-19)

Read `plans/archive/role-pilot/reference/findings.md`, rows F-07, F-11, F-12 and F-19. This step applies the standard to the screens of one area.

## Read first

- `plans/archive/role-pilot/reference/screen-standard.md`, parts 2 to 5.
- The record of step `t03-screen-helpers`: the filters, `can`, the macro of the marks, the helper `tests/web/screen_text.py`.
- The templates and the route modules in `touches`.

## Change

- Write the text test first, in the new test file of `touches`. For each page of the area, sign in as a role that may open it, on a database that holds an application in each state (use the fixtures of `tests/web/conftest.py`; add a fixture when one is missing). The test passes when the helper of `tests/web/screen_text.py` finds no problem.
- Change each template of the area:
  - Each code value shows its label. Each user shows the display name. Each party, collateral, credit request and loan shows a name. An application shows its number and its principal applicant.
  - Each amount, rate, date and time uses its filter. No value shows as `None` or as an empty place.
  - Each ID of the specification shows with its name. Each obligation class shows in words.
  - One term for one thing, as the glossary says. Use "status", not "state". Use "outcome" for the value of a determination.
  - An act (a button, a form, a link to a form) shows only when `can` is true for its operation and the status of the application allows the act. Where the standard asks for it, show the reason in one sentence.
  - No link leads a role to a page that answers Error 403.
- Keep each `id` and `name` of a form field. The tests and the job aid walks use them.
- If a page needs a value that no operation gives, do not read the database from the screen. Use `names.resolve`. If that is not enough, write the need under "Resume notes".
- The HMDA register shows a column head in words for each field, and the rows in a table that a person can read without a scroll to the side for the main fields. Put the other fields in a part that opens.
- The page of an entity shows the name of the entity in words in the title, the label of each attribute, the source and the verification status in words, and the user by display name.
- The requirement numbers beside a field show as "Requirement 171", with the link.
- The pages that show the specification, the trace and the list of operations hold technical names by design. Mark those parts with `data-raw` so that the text test does not check them.
- The administration pages show an act only to an administrator. The clock form says which date the demonstration data expects.

## Do not change

- What an act does. The operations (but the files of `touches`). Templates of another area. Files outside `touches`. The `gate` command.

## Done when

- The text test of the area passes for each page of the area.
- `python3 scripts/check_terms.py` finds no forbidden word in the template folders of the area.
- The gate passes.

## Record

Date: 2026-12-08. The gate passed (exit code 0). The web and API part ran 1021 tests. The gate is slow: allow more than 40 minutes.

Decisions:

- The functions that put a stored value into words are in `routes/facts.py`. The report and administration routes use them.
- The proposer of a parameter change sees no button to approve it. The page says that another Administrator must approve.
- The fact page shows no link to edit when the application is final, or for a loan, a credit decision or a disbursement.
- A money cell of the fact page holds the stored text in `data-value`. A test of `tests/web/test_forms.py` reads it.
- The exclusion form of the HMDA register is now a list of the credit requests of the quarter. The `id` and the `name` did not change.
- The appraiser has no navigation entry "Specification", because that page answered Error 403.
- The expected date of the demonstration is a constant in `routes/admin.py`. A test compares it with the seed data.
- Some older assertions in `tests/web/test_admin.py` and `tests/web/test_reports.py` now expect labels and names.

Open points (not in `touches` of this step):

- Defect: `reports.retention` answers Error 422 after a notice is sent. The retention class of a sent notice (`reg_z_disclosure`, `ecoa_notice`) is not in `data/reference/retention_rules.csv`. The screen now says that it cannot make the report. The operation needs a repair.
- No operation gives the application of a valuation, a document or a fee. The fact page of such a row can show the link to edit when the application is final.
- `parameters` have no label in the data. The screen makes the label from the name.
- The label "Underwriting standard results" of the catalog holds a word that the glossary does not permit. The fact screens replace it.
- The edit page (`templates/forms`) is not part of this step.

## Resume notes

(none)

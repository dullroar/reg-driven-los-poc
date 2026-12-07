---
id: s07-notice-incompleteness
status: pending
depends_on: [s01-flood-escrow]
touches:
  - src/los/operations/notices.py
  - src/los/notices/content.py
  - src/los/services/disclosures.py
  - src/los/services/daily.py
  - tests/api/test_notices_fees.py
  - tests/notices/test_n01_n03.py
  - tests/services/test_daily.py
  - tests/services/test_disclosures.py
  - docs/spec/issues/systest-s07-incompleteness-cure-period.md
lane: notices
gate: python3 scripts/dev.py test tests/api/test_notices_fees.py tests/notices tests/services && python3 scripts/check_issues.py && python3 scripts/dev.py check
agent: claude
fallback: codex
claimed_by: ""
claimed_at: ""
evidence: ""
---
# Let N-02 (notice of incompleteness) be previewed and sent, and close the cure period

## The finding (SYS-D07, medium)

Case EC-16 marks an application incomplete with two missing items. `notices.send` for N-02 answers 400: "the notice N-02 has no send or preview in this operation" (the table `NOTICES` in `src/los/operations/notices.py` has no N-02). So DL-09 can only be met by a decision. 50 days later the daily job leaves the application `incomplete`: it never closes it for incompleteness.

## Read first

- Specification section 7.2, DL-09, section 6.1 (`incomplete`, `closed_incomplete`), section 8, N-02. 12 CFR 1002.9(c)(2) as the specification quotes it.
- `src/los/operations/notices.py` (`NOTICES`), `src/los/notices/content.py` (the `nXX_data` functions), `src/los/services/disclosures.py`, `src/los/services/daily.py`.
- `data/reference/notices.csv` (row N-02) and the template `N-02.txt.j2`.

## Change

- Write tests first: (1) the preview of N-02 lists each missing item and the date by which the applicant must supply them; (2) `notices.send` for N-02 returns 200 and meets DL-09; (3) N-02 is refused when the application is not `incomplete`; (4) when the date in the notice passes with no items supplied, the daily job moves the application to `closed_incomplete` and lists it in `closed_incomplete`; (5) `applications.items_supplied` before that date stops the closing.
- Add N-02 to `NOTICES`, with a content function and a send function. The cure period is a parameter if one exists; if none exists, write the issue file `docs/spec/issues/systest-s07-incompleteness-cure-period.md` (kind `gap`, status `deferred`) and use 30 calendar days from the send date, the restrictive reading named in the issue.

## Do not change

- The specification. Files outside `touches`. The `gate` command.

## Done when

- The path of case EC-16 sends N-02 and the daily job closes the application after the cure period.
- The gate passes.

## Record

(none yet)

## Resume notes

(none)

---
id: c15-retention
status: done
depends_on: [c09-notices-core]
touches:
  - src/los/retention.py
  - data/reference/retention_rules.csv
  - tests/test_retention.py
  - docs/spec/issues/c15-retention-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require RR-1 RR-2 082
claimed_by: claude sonnet
claimed_at: "2026-12-04T18:08:34Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Write the record retention rules

Each document and each communication carries a retention class. The disposal date is computed from the class and from the events of the application. It is never typed.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 9 (all).
- `docs/institution/decisions.md`: the retention periods that the regulations leave to the institution.
- `plans/los-poc/architecture.md`: section 8.
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- `data/reference/retention_rules.csv`: one row for each row of the table in specification section 9, with `spec_id` `082`, a short `record_type` code (for example `ecoa_consumer`, `ecoa_business`, `ecoa_business_large`, `trid_evidence`, `closing_disclosure`, `reg_z_other`, `hmda_register`, `flood_form`, `flood_notice_receipt`, `credit_review_file`, `appraisal_exemption`, `origination_snapshot`), the period, the unit (`months`, `years`, `days`, `while_owned`, `life_of_loan_plus_years`), what it runs from, the mark and the citation. A period that the specification marks **[P]** names the parameter `retention_policy_years_after_payoff`.
- `src/los/retention.py`: `retention_class_for(document_type or notice_id, context) -> list[str]`: the classes that apply to a record (a notice of action on consumer credit is `ecoa_consumer`; a Loan Estimate is `trid_evidence`; and so on); `disposal_date(rt, record) -> date | None`: the latest date among the classes that apply (the longest period wins); `None` means keep (while the institution owns the loan, an open legal hold, an investigation, or an open credit review). Mark with `@implements("RR-1", "082")`.
- RR-2 (`@implements("RR-2")`): withdrawn, denied and incomplete applications use the same schedule as originated ones; for a denied application the disposal date is never before the end of the review window of DL-19 and never while a review is open (`under_review`, or an open DL-20 or DL-21 row).
- The regime C case: 60 days, or 12 months when the applicant asks in writing in that time for the reasons or for retention (an event `retention_requested`).
- `set_retention_class(rt, document_id or communication_id)` stores the class on the record (`document.retention_class` is a fact; for a communication, register the class in `notices.csv` column `retention_class` and read it from there; do not change the `communication` table).
- `disposal_report(rt, today) -> list`: the records that can be disposed of. The proof of concept deletes nothing.
- Tests with `pytest.mark.spec("RR-1", "RR-2")`: 25 months for consumer credit and 12 months for business credit from the notification date; the two regime C cases; the longest period wins when two classes apply; a legal hold gives `None`; a denied application inside the review window is not in the disposal report.

## Do not change

- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- c09-notices-core: the `communication` table and `notices.csv`.
- c02-events: the event log.

## Done when

- Each row of the table in section 9 has a row in the CSV.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes).

## Resume notes

(none)

---
id: c13-closing
status: pending
depends_on: [c12-gates-decision, c05-deadlines-notice-clocks, c06-deadlines-conditions]
touches:
  - src/los/workflow/closing.py
  - src/los/workflow/gates/g05_g07.py
  - src/los/db/schema/48_closing.sql
  - data/reference/attributes.d/c13-closing.csv
  - tests/workflow/test_closing.py
  - tests/workflow/test_gates_g05_g07.py
  - docs/spec/issues/c13-closing-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require G-05 G-06 G-07 IC-3 201 202 203
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Write closing, disbursement and booking with their gates and the origination snapshot

The last three acts of origination: the borrower signs (consummation), the money moves (disbursement), the loan goes on the books (booking). Each act has a gate. The terms are reconciled three ways: approved, executed, booked.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II sections 3.13, 7.3 (G-05 to G-07), 10 (IC-2, IC-3), DL-R2, test AT-15.
- `plans/los-poc/architecture.md`: sections 6 and 11.
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- `src/los/db/schema/48_closing.sql`: `origination_snapshot` (`loan_id`, `written_at`, `written_by`, `content` as JSON) with triggers that refuse UPDATE and DELETE.
- G-05 (before consummation; `context`: `consummation_date`), one blocker for each failed item: no current determination of the application is `indeterminate`; `earliest_consummation_date` is reached; the deadlines DL-13 to DL-17, DL-24, DL-25 and DL-26 to DL-29 are `met`, `waived` or `not_applicable` (use `condition_blocker`); when a stock purchase exists, its at-risk disclosure is on file (`at_risk_disclosure_id`); `joint_intent_evidence` is on file when the application has two or more applicants; each entity borrower row has `signing_authority_evidence`; the executed terms equal the approved terms (`reconcile(..., "approved", "executed")` is empty: requirement 201).
- G-06 (before each disbursement; `context`: `disbursement_id`): the status is `consummated` or `funded`; each collateral link has its lien position confirmed (a fact `lien_position_confirmed` Bool on `collateral_link`: add it in `data/reference/attributes.d/c13-closing.csv` and write an issue); for a designated loan the flood policy is in force (the DL-28 row is `met`) and a hazard insurance policy row exists for each collateral with a structure; when AR-19 names contributed capital and the disbursement is not nominal, the contributed capital is verified (`contribution_before_first_advance` is `Y`); the payee is verified (`payee_verification`); `authorized_by` and `released_by` are different users (requirement 203), and the user who last changed the payee is not the releaser, unless a compensating control exists (`check_duty_pair`).
- G-07 (before booking; `context`: `loan_id`): the booked terms equal the executed terms on amount, rate, dates, accrual basis and payment terms (requirement 202); the loan has `gl_account_map`, `call_report_category`, `risk_weight`, `cecl_segment` and the YBS flags; the snapshot can be written.
- `src/los/workflow/closing.py`: `record_executed_terms(rt, credit_request_id, terms, *, by)`; `consummate(rt, application_id, *, by, consummation_date)`: G-05, then EV-16, create the `loan` entity for each credit request, transition to `consummated`; `authorize_disbursement(rt, loan_id, amount, payee, *, by, purpose_allocation_id=None) -> disbursement_id`; `change_payee(...)`; `release_disbursement(rt, disbursement_id, *, by)`: G-06, EV-17, transition to `funded` on the first release; `book(rt, loan_id, booked_terms, classification, *, by)`: record the booked terms, set the classification facts (risk weight from AR-19: the parameter value for `hvcre`, else the value that the caller gives; YBS flags from the current AR-14 determination), G-07, write the snapshot, EV-18, transition to `booked`.
- The snapshot content: the current fact versions of the application, its parties, credit requests, collateral and valuations relied on; the current determinations with their inputs; the ratings; the pricing; the three term sets. It is written once. Mark with `@implements("IC-3")` on the reconciliation use and `@implements("103", "197")` on the snapshot writer.
- Each of these functions refuses with `ControlError` and the blockers when its gate fails. Nothing else writes EV-16, EV-17 or EV-18.
- Tests with `pytest.mark.spec(...)`: a small helper builds an approved application directly in the database (facts, determinations, deadline rows) so that each test changes one thing. G-05: a pass; each blocker; the AT-15 case in small: a designated flood loan is blocked until the policy event and the N-06 receipt event are on file (do not use the `AT-15` mark). G-06: the same user authorizes and releases (blocked). G-07 and IC-3: a booked rate that differs by one basis point (0.010) blocks booking; equal terms pass; the snapshot can not be changed or written twice.

## Do not change

- `src/los/workflow/gates/__init__.py` and `g01_g04.py`.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- c12-gates-decision: the gate frame.
- c08-decision: `record_terms`, `reconcile`, `check_duty_pair`.
- c04, c05, c06: the deadline rows and `earliest_consummation_date`.

## Done when

- Each condition of G-05 to G-07 in the specification maps to one blocker code. List the codes in the record.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes).

## Resume notes

(none)

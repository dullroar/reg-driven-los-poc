---
id: c12-gates-decision
status: done
depends_on: [c08-decision, c09-notices-core, c04-deadlines-engine]
touches:
  - src/los/workflow/gates/__init__.py
  - src/los/workflow/gates/g01_g04.py
  - src/los/workflow/fees.py
  - tests/workflow/test_gates_g01_g04.py
  - tests/workflow/test_fees.py
  - tests/workflow/test_decision.py
  - data/reference/attributes.d/c12-gates-decision.csv
  - docs/spec/issues/c12-gates-decision-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require G-01 G-02 G-03 G-04 058
claimed_by: ""
claimed_at: ""
evidence: "gate passed 2026-12-04: dev.py check 1301 passed; trace.py require ok"
---

# Write the gate frame and the gates before fees, verification, decision and adverse action

A gate is a hard stop before an act. It returns the list of what blocks the act, with the specification ID behind each blocker, so that a screen can show it.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 7.3 (G-01 to G-04), DT-1, test AT-21; the `details` keys of the rules that the gates read are in the step files `plans/los-poc/steps/b*-ar*.md`.
- `plans/los-poc/architecture.md`: section 11.
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- `src/los/workflow/gates/__init__.py`: the dataclasses `Blocker(code, text, spec_id)` and `GateResult(passed, blockers)`; the decorator `gate(gate_id)` that fills the registry `GATES`; `check(rt, gate_id, application_id, **context) -> GateResult`; helpers that gates share: `determination_blockers(rt, application_id, rule_ids)` (an `indeterminate` or absent determination is a blocker, DT-1), `condition_blocker(rt, application_id, deadline_rule_id)` (reads the deadline rows: `met`, `waived` and `not_applicable` pass; a missing row passes only when the rule does not apply). An approved override with authority passes (use `effective_outcome`).
- G-01 (`context`: `credit_request_id`, `fee_type`): on a credit request with AR-04 `covered`, a fee other than a bona fide credit report fee (`fee_type` `credit_report`) needs the Loan Estimate received by the consumer (EV-05 with a receipt, actual or presumed and reached) and EV-06 on file. G-02: on a TRID loan, requiring verification documents needs EV-05.
- `src/los/workflow/fees.py`: `impose_fee(rt, credit_request_id, fee_type, amount, *, by, payee_party_id=None) -> fee_id`: check G-01, then create the `fee` entity with `imposed_at`. A blocked fee raises `ControlError` with the blockers in the message. Mark with `@implements("058")`.
- G-03 (before the credit decision), one blocker for each failed item: the application status is `complete` or `underwriting`; AR-10 is not `ineligible` and AR-10, AR-11, AR-12 are decided; AR-11 is not `prohibited_speculation` or `portfolio_cap_exceeded`; AR-12 has `record_on_file` true; AR-15 is `within_limit`; the identity of each borrower is verified (`identity_verification` has a result `verified`) and `alert_status` is `none` or each red flag has a disposition; for each real estate collateral link, the valuation that is `relied_on_for_decision` meets the AR-13 outcome (`credential` `state_certified` for `appraisal_certified`; `state_certified` or `state_licensed` for `appraisal_licensed_or_certified`) and, when AR-13 has `interior_visit_required`, `interior_inspection` is `Y`. The underwriting standards and the approver authority are checked by `record_decision`; do not repeat them. A denial does not need every item: with `context["decision"] == "deny"` only the status item applies.
- G-04 (before an adverse action notice; `context`: `decision_id`): the decision has ranked reasons from the code set; a reviewer other than the decider confirmed the reasons against the file (a fact `reasons_reviewed_by` on the decision: add the attribute in `data/reference/attributes.d/c12-gates-decision.csv` if the catalog has none, and write an issue); when AR-17 is `content_required`, the credit report facts that N-01 prints exist; the review-rights text is available (the parameter that holds it, or the template block).
- Tests with `pytest.mark.spec(...)`: the AT-21 case in small: on a TRID loan with no Loan Estimate receipt, an appraisal fee is blocked by G-01 and a credit report fee is allowed; after the receipt and EV-06 it is allowed; on a loan that is not TRID nothing blocks. For G-03: a full pass, and one test for each blocker. For G-04: a pass and each blocker. Insert determination rows directly where that is simpler than running the rules. Do not use the `AT-21` mark.

## Do not change

- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- c08-decision: `record_decision` calls gate `G-03` when it is registered.
- c09-notices-core: N-01 data.
- c04-deadlines-engine: deadline rows.
- The rule steps: outcome names and `details` keys.

## Done when

- Each condition of G-01 to G-04 in the specification maps to one blocker code. List the codes in the record.
- The gate passes.

## Record

Gate: `python3 scripts/dev.py check && python3 scripts/trace.py require G-01 G-02 G-03 G-04 058`. Result: 1301 tests passed; all 5 IDs have markers. Date: 2026-12-04.

Interface: `los.workflow.gates` has `Blocker`, `GateResult`, `gate`, `GATES`, `check(rt, gate_id, application_id, **context)`, `determination_blockers`, `condition_blocker`. `los.workflow.fees.impose_fee(rt, credit_request_id, fee_type, amount, *, by, payee_party_id=None)`.

Blocker codes:
- G-01: `G01_REQUEST_NOT_IN_APPLICATION`, `G01_NO_LOAN_ESTIMATE_RECEIPT`, `G01_NO_INTENT_TO_PROCEED`, and `AR-04_MISSING` / `AR-04_INDETERMINATE`.
- G-02: `G02_NO_LOAN_ESTIMATE`.
- G-03: `G03_STATUS`, `G03_AR10_INELIGIBLE`, `G03_AR11_PROHIBITED_SPECULATION`, `G03_AR11_PORTFOLIO_CAP_EXCEEDED`, `G03_AR12_NO_RECORD`, `G03_AR15_NOT_WITHIN_LIMIT`, `G03_IDENTITY_NOT_VERIFIED`, `G03_ALERT_NOT_DISPOSITIONED`, `G03_VALUATION_MISSING`, `G03_VALUATION_CREDENTIAL`, `G03_INTERIOR_INSPECTION`, and `<rule>_MISSING` / `<rule>_INDETERMINATE` for AR-10, AR-11, AR-12, AR-15, AR-13.
- G-04: `G04_DECISION_UNKNOWN`, `G04_NO_REASONS`, `G04_REASON_NOT_IN_CODE_SET`, `G04_REASONS_NOT_REVIEWED`, `G04_REVIEWER_IS_DECIDER`, `G04_CONSUMER_REPORT_CONTENT`, `G04_REVIEW_RIGHTS_MISSING`.

The fixture `drt` of `tests/workflow/test_decision.py` now inserts the AR-10, AR-11, AR-12 and AR-15 determinations, a verified identity and alert status `none`. One new test shows that G-03 blocks a decision. Issue file: `docs/spec/issues/c12-gates-decision-reasons-reviewed-by.md` (the fact `reasons_reviewed_by`).

## Resume notes

Orchestrator, 2026-12-04. Four attempts blocked here, for a cause outside the worker. `record_decision` of `c08` (`src/los/workflow/decision.py`, `_gate_blockers`) calls G-03 as soon as the gate is registered. When this step registers G-03, 11 tests in `tests/workflow/test_decision.py` fail, because their fixture has no AR-10, AR-11, AR-12 determinations, no verified identity and no red flag disposition (for example "The decision gate G-03 blocks: The determination AR-10 of 'APP1' is not on file").

What changed: `tests/workflow/test_decision.py` is now in `touches`. Change only the setup (fixtures and helpers) of that file so the application satisfies G-03: insert the determinations, the identity verification and the alert status that G-03 reads. Do not remove a test, do not remove or weaken an assertion, and do not change `src/los/workflow/decision.py`. Add one test there that a decision on an application that G-03 blocks raises `ControlError` with the G-03 blocker text.

A partial implementation from the earlier attempts is at the tag `keep/c12-partial` (commit b536e65): the gate frame, G-01 to G-04 and `impose_fee`. Read it with `git show keep/c12-partial --stat` and `git show keep/c12-partial:<path>`, and reuse what is correct.

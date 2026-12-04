---
id: c17-services-review
status: done
depends_on: [c16-services-intake, c05-deadlines-notice-clocks, c08-decision, c10-notices-rest, c12-gates-decision]
touches:
  - src/los/services/decision.py
  - src/los/services/review.py
  - src/los/services/daily.py
  - src/los/services/disclosures.py
  - src/los/commands/daily.py
  - tests/services/test_decision.py
  - tests/services/test_review.py
  - tests/services/test_daily.py
  - tests/services/test_disclosures.py
  - docs/spec/issues/c17-services-review-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require 079 094 061
claimed_by: claude sonnet
claimed_at: "2026-12-04T19:21:43Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Write the services for the decision notice, credit review and the daily job

The services after the decision: send the notice of action, handle a request for credit review under 12 CFR Part 617, send the disclosures, and the daily job that marks missed deadlines and expired periods.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II sections 6.1, 7.2 (DL-08 to DL-12, DL-18 to DL-23), 8 (N-01, N-09), tests AT-16 and AT-17.
- `plans/los-poc/architecture.md`: section 3.
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- `src/los/services/decision.py`: `decide(rt, application_id, decision, *, by, ...)` calls `record_decision`; `send_notice_of_action(rt, application_id, decision_id, *, by, method)`: gate G-04, then N-01 to the designated recipient with copies to the other primary applicants; `record_notice_receipt(rt, application_id, received_on, *, by)` (EV-11 with `received_at`; this starts DL-19); `accept_counteroffer`, `reject_counteroffer`, `accept_commitment` (transition to `closing_prep`), `commitment_not_accepted`. Mark with `@implements("061", "094")`.
- `src/los/services/review.py`: `request_review(rt, application_id, received_on, *, by) -> ReviewRequest(timely, reason)`: when `review_request_is_timely` is true, record EV-13 and transition `denied` to `under_review`; when it is not, record the event `review_request_out_of_time`, open no committee task and change no state; `schedule_committee(rt, application_id, meeting_date, *, by)` (event `committee_meeting_scheduled`; refuse a date that leaves less than the notice period, unless the applicant agreed, which the caller passes as `applicant_waived_notice=True`); `request_independent_evaluation(...)` (DL-22), `evaluator_list_sent(...)`, `evaluator_engaged(...)` (DL-23); `committee_decision(rt, application_id, upheld, reasons, *, by)`: N-09, then transition to `denied` (upheld) or `underwriting` (reversed; the first `action_taken` stays, WF-2). Mark with `@implements("079")`.
- `src/los/services/disclosures.py`: one function for each disclosure act, each of which builds the data, sends the notice and so records the event that the deadline rows wait for: `send_loan_estimate`, `record_loan_estimate_receipt`, `send_closing_disclosure`, `record_closing_disclosure_receipt` (EV-14), `send_appraisal_rights_notice` (N-03), `deliver_valuation_copy`, `send_fca_disclosure` (N-04), `send_rate_review_notice` (N-05), `send_flood_notice` (N-06), `record_flood_notice_receipt`, `send_flood_escrow_notice` (N-07), `send_territory_notice` (N-11, and the fact `territory_notice_sent_on`), `request_monitoring_information` (N-10; only when `should_request` is true).
- `src/los/services/daily.py`: `run_daily(rt, today=None) -> Summary`: `mark_missed`; refresh the class O warnings; close an `incomplete` application whose cure period (DL-09a) ended (transition to `closed_incomplete`); expire a counteroffer after `counteroffer_expires_at` (transition to `denied`, and DL-10 follows); open an escalation task for each class M deadline that is due today. `src/los/commands/daily.py`: the command `los daily [--db PATH] [--today DATE]`.
- Tests: AT-16 values through the services (notice received 2027-04-05; a request on 2027-05-05 is timely and moves the state; a request on 2027-05-06 is logged and moves nothing); AT-17 values (meeting 2027-06-01); a committee reversal keeps the first `action_taken`; the daily job closes an incomplete application the day after the period and not on the last day; a missed DL-08. Do not use the `AT-` marks.

## Do not change

- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- The steps in `depends_on`.

## Done when

- Each notice N-01 to N-11 can be sent through one service function.
- The gate passes.

## Record

Gate: `python3 scripts/dev.py check && python3 scripts/trace.py require 079 094 061`. Result: 1342 passed; 3 IDs have their markers. Date: 2026-12-04.

Public functions (all take `rt` first; `by` is the acting user):

- `los.services.decision`: `decide(rt, app, decision, *, by, **record_decision_args) -> decision_id`; `send_notice_of_action(rt, app, decision_id, *, by, method, sent_at=None) -> [communication_id]` (gate G-04 for an adverse decision; a counteroffer also records `counteroffer_notified`); `record_notice_receipt(rt, app, received_on: date, *, by, basis="actual")`; `accept_counteroffer(rt, app, *, by, accepted_at=None)` (records the approved terms, `counteroffer_accepted`, goes to `approved`); `reject_counteroffer`, `accept_commitment`, `commitment_not_accepted`.
- `los.services.review`: `request_review(rt, app, received_on, *, by) -> ReviewRequest(timely, reason)`; `schedule_committee(rt, app, meeting_date, *, by, applicant_waived_notice=False)`; `record_committee_notice_sent`; `request_independent_evaluation`; `evaluator_list_sent(rt, app, evaluators, *, by)` (exactly 3 names); `evaluator_engaged(rt, app, evaluator, *, by)`; `committee_decision(rt, app, upheld, reasons, *, by, method="us_mail", sent_at=None) -> [communication_id]`. The committee task has kind `committee_review`.
- `los.services.disclosures`: `recipients_of(rt, app)`; `record_receipt_of_notice(rt, app, notice_id, received_at, *, by, basis)`; `send_loan_estimate`, `record_loan_estimate_receipt`, `send_closing_disclosure`, `record_closing_disclosure_receipt`, `send_appraisal_rights_notice`, `deliver_valuation_copy`, `send_fca_disclosure`, `send_rate_review_notice`, `send_flood_notice`, `record_flood_notice_receipt`, `send_flood_escrow_notice`, `send_territory_notice`, `request_monitoring_information`. Each send function takes `by`, `method` and `sent_at=None`.
- `los.services.daily`: `run_daily(rt, today=None) -> Summary(today, missed, closed_incomplete, counteroffers_expired, escalations)`; the task kind of an escalation is `deadline_escalation`. The command is `los daily [--db PATH] [--today DATE]`.

Open issues written: `docs/spec/issues/c17-services-review-committee-decision-record.md` (the committee decision is an event, not a `credit_decision`) and `docs/spec/issues/c17-services-review-deadline-events.md` (event names of N-03, N-11, DL-20; the parameter `institution_address` is in no data file).

The module `los.services.decision` uses the private helper `los.workflow.decision._approved_terms` for `accept_counteroffer`, so that an accepted counteroffer and an approval build the same term set.

## Resume notes

(none)

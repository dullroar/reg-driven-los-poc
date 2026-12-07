# Review findings: operations and HTTP API

### R1 `facts.record` lets any user set the facts that only a controlled act may set

- Kind: code
- Specification: Part II 3.13 `DISBURSEMENT`: "`released_by` must differ from `authorized_by`". G-06 (7.3): "authorizer and releaser are different users (203)". IC-2 (10): "authorize versus release disbursement" is enforced by the system. 3.11: `reasons_reviewed_by` ... "G-04 needs one user who is not in `decided_by`"; "The reviewer of the adverse reasons is added by a separate act (G-04)". N-R1: "Reasons print in ranked order and may not be edited as free text." WF-2: "Entering `Denied` ... sets `action_taken` exactly once." 3.13 `LOAN`: `ybs_young`, `ybs_beginning`, `ybs_small` are "Copied at booking from the current AR-14 determination". F-3: "No regulatory classification is keyed in directly." Architecture 13.1: an operation "holds no rule" and a screen act goes through its own operation.
- Code: `src/los/operations/facts.py`, `record_facts` (`facts.record`): the decorator has no `roles`. The handler refuses only class D (`if attr.obligation_class == "D": raise FactError(...)`) and a restricted entity (`_target`). It accepts every other entity, so `disbursement`, `credit_decision`, `loan` and `application` pass. `_OWN_OPERATION` in `applications.py` protects only `add_child`, not `facts.record`. `src/los/operations/disbursements.py`, `_item`: `released = item["released_by"] is not None` and `item["state"] = "released" if released else "authorized"`.
- Problem: The attributes of `disbursement`, `credit_decision`, `loan` and `application.action_taken` have class M or E, so the D check does not stop them. Any signed-in user can do these acts through `facts.record`:
  - Set `disbursement.released_by` and `released_at`. This marks a disbursement as released with no G-06 check and no IC-2 check.
  - Write `credit_decision.reasons_reviewed_by`. This passes G-04 without the confirm act.
  - Change `credit_decision.adverse_reasons`, `decided_by` or `authority_basis` after the decision.
  - Set `application.action_taken` a second time.
  - Key `loan.ybs_*` by hand.

  The specification keeps each of these for one act with its gate or control: release, confirm reasons, decide, the state transition, and booking.
- Test: Authorize a disbursement D as u-fauth, with G-06 blocked (no flood policy). As u-officer, send `POST /api/v1/entities/disbursement/D/facts` with `{"values": {"released_by": "u-frel", "released_at": "2027-04-01T10:00:00-05:00"}, "source": "staff_observed"}`. Required: a refusal (403 or 422) and `disbursements.list` still shows state `authorized`. The code gives 200 and state `released`. Run the same test on `credit_decision/<id>/facts` with `reasons_reviewed_by` sent by the decider: required, a refusal. Run it on `application/<id>/facts` with `action_taken` on a denied application: required, a refusal.
- Confidence: high

### R2 `applications.add_child` creates a fee and goes around gate G-01

- Kind: code
- Specification: G-01 (7.3): "Imposing any fee other than a bona fide credit report fee (TRID loans)" needs "EV-05 received by consumer and EV-06 recorded". 3.7 `FEE.imposed_at`: "Must not precede intent to proceed, except a bona fide credit report fee". AT-21.
- Code: `src/los/operations/applications.py`, `add_child`: `_OWN_OPERATION = frozenset({"credit_request", "purpose_allocation", "pricing_terms", "valuation", "credit_decision", "loan", "disbursement"})`. `fee` is not in that set. The handler then runs `create_row(rt, child, ...)`, `record_facts(...)`, and `if child == "fee": pricing_service.derive_fee_flags(...)`. It has no gate check and no `roles`.
- Problem: `fees.charge` runs G-01, but `POST /entities/credit_request/{id}/children/fee` writes the same fee with no gate, for any role. The client can also set `imposed_at` to any time. The same path also makes `stock_purchase` and `insurance_policy` rows outside any act.
- Test: Take a TRID credit request CR. The Loan Estimate is not received and EV-06 is not recorded. As u-officer (or u-frel), send `POST /api/v1/entities/credit_request/CR/children/fee` with `{"values": {"fee_type": "appraisal", "amount": "500.00"}, "source": "applicant_stated"}`. Required: 409 `gate_blocked` with a G-01 blocker, as `fees.charge` gives. The code gives 200.
- Confidence: high

### R3 `notices.record_receipt` lets a person key a "presumed" receipt on any day, and an "actual" receipt with no evidence

- Kind: code
- Specification: 3.10 `COMMUNICATION.receipt_basis`: "`actual` (with evidence) or `presumed` (computed by rule)". CAL-2: "considered received 3 BD-P after it is delivered or placed in the mail, unless actual earlier receipt is evidenced". DL-05 and AT-03.
- Code: `src/los/operations/notices.py`, `record_receipt`: `body={"received_on": "Date", "evidence": "Text?"}`, then `received_at = datetime.combine(call.body["received_on"], time(12, 0), ...)` and `record_communication_receipt(..., call.body.get("evidence") or "actual", ...)`.
- Problem: The client chooses both the day and the basis. A `presumed` receipt is not computed from the send date, so a user can key the mailing day as the presumed receipt. An `actual` receipt needs no evidence document; the field holds only the word. This moves the DL-05 waiting period and lifts G-01 early.
- Test: A Closing Disclosure is mailed Tue 2027-03-09 (communication C). Send `POST /api/v1/communications/C/receipt` with `{"received_on": "2027-03-09", "evidence": "presumed"}`. Required: a refusal, or a presumed receipt computed as Fri 2027-03-12, with earliest consummation under DL-05 staying Tue 2027-03-16. The code records 2027-03-09 and the earliest date becomes Fri 2027-03-12.
- Confidence: medium (the function `los.notices.send.record_receipt` may check the date; the operation does not)

### R4 `deadlines.record_condition` has no role and needs no evidence

- Kind: code
- Specification: 7.2, "Act that meets a condition": "A user with the role of the act records the plain event through the operation `deadlines.record_condition`, and the evidence of the act is a document or note on the event."
- Code: `src/los/operations/extra_h09.py`, `record_condition`: `@operation(... body={"condition": "Code", "note": "Text?"})` with no `roles`. The note is optional: `payload={"note": note} if note else None`. No field carries `evidence_document_ids`.
- Problem: Any user records `flood_determination_completed`, `lending_limit_checked` or `territory_requirement_met`. This meets DL-26, DL-34 and DL-33 and clears G-05, with no evidence on the event.
- Test: As u-frel (funding_releaser), send `POST /api/v1/applications/A/conditions` with `{"condition": "lending_limit_checked"}`. Required: a refusal (403 `role`), and with a valid role a refusal when neither a note nor a document is given. The code gives 200, and `deadlines.list` shows the DL-34 condition `met`.
- Confidence: high for the code. The role for each condition is not named in the specification (see R19).

### R5 Any user approves a determination override, with a free-text authority and any outcome

- Kind: code
- Specification: 3.9 `override`: "Outcome, reason, approver, authority." 3.7: "A user with the compliance role may override a derived flag." AR-14: "A person with authority may override it with the second-person approval of IC-2." 7.3: a gate item passes when "overridden by an approved exception with authority". 3.9 `outcome`: "Rule-specific".
- Code: `src/los/operations/determinations.py`, `approve_override` has no `roles`: `authority = call.body.get("authority") or ", ".join(call.user["roles"])`. `request_override` sends `call.body["outcome"]` (type `Text`) as it is. The docstring says it refuses only "an empty outcome or reason". `_summary`: `"effective_outcome": approved[-1]["outcome"] if approved else item.outcome`.
- Problem: A closer or a loan officer can approve an override of AR-03, AR-04, AR-05 or AR-08, which turns off TRID, HPML or HMDA rows. The client types the authority. No outcome is checked against the `OUTCOMES` of the rule, so an outcome such as `x` makes `AR-04=covered` false and the TRID deadline rows become `not_applicable`.
- Test (1): For a fee flag determination (`finance_charge`), u-officer requests the outcome `false` and u-closer approves. Required: 403, because the compliance role is needed. The code gives 200.
- Test (2): For an AR-04 determination, request the outcome `banana`. Required: 422 or 403. The code gives 200.
- Confidence: medium (`los.rules.determinations` may check the outcome; the operation does not check the role)

### R6 A compensating control names its own users from the request body, and any role approves it

- Kind: code
- Specification: 3.11: "A compensating control is recorded with its approver in one act, and the approver is not the recorder (CD-2)." IC-2: incompatible duties "blocked, or a compensating-control record is required". `src/los/controls.py`: "The approver is neither of the two users."
- Code: `src/los/operations/decisions.py`, `record_compensating_control`: `body={"pair": "Text", "reason": "Text", "first_users": "List", "second_user": "Text"}`, passed as given (`first_users=body["first_users"], second_user=body["second_user"]`). Neither this operation nor `approve_compensating_control` has `roles`. The approve docstring refuses only "the requester or one of the users of the pair". `controls.has_compensating_control` matches only `application_id` and `duty_pair`.
- Problem: The users of the pair are claims of the requester. They are not read from the facts (`who_entered`). A requester can name two other users, and then the real second user (the decider) approves the request. The control then covers the pair for every user on the application.
- Test: u-appr1 enters the financial facts of A. u-officer sends `POST /applications/A/compensating-controls` with `{"pair": "enter_facts_vs_approve", "reason": "r", "first_users": ["u-uw2"], "second_user": "u-uw2"}`. u-appr1 approves it, then u-appr1 records the decision. Required: the approval is refused (403 `control`), because u-appr1 is the user who entered the facts and is the decider. The code allows the approval and then the decision.
- Confidence: medium (the service may compare with `who_entered`; the operation passes the claimed users)

### R7 `fees.charge` does not check that the credit request belongs to the application of the path

- Kind: code
- Specification: G-01 (7.3), checked for the application of the fee. AT-21.
- Code: `src/los/operations/fees.py`, `charge_fee`: `check(call.rt, "G-01", application_id, credit_request_id=body["credit_request_id"], ...)` with `application_id` from the path. Then `impose_fee(call.rt, body["credit_request_id"], ...)`. No query joins `credit_request.application_id` to the path. `disbursements.authorize` does make this check (`owned = ...`).
- Problem: When G-01 reads its events from the application of the path, a fee on application A2 passes on the events of application A1.
- Test: A1 has its Loan Estimate received and EV-06 recorded. A2 is TRID and has neither. Send `POST /api/v1/applications/A1/fees` with `{"credit_request_id": "<CR of A2>", "fee_type": "appraisal", "amount": "500.00"}`. Required: 404 (not a credit request of A1) or 409 G-01. If the gate uses the path application, the code gives 200.
- Confidence: medium

### R8 The committee decision does not record the deciding users and does not exclude the decision maker of the reviewed loan

- Kind: code
- Specification: 3.11: the committee decision "is an event `committee_decision_made` with a payload: the outcome ..., the ranked reasons for an upheld denial, and the deciding users". `docs/institution/decisions.md` P-7: "The decision maker of the reviewed loan is excluded."
- Code: `src/los/operations/reviews.py`, `committee_decision`: `body={"upheld": "Bool", "reasons": "List?"}` with no `roles`. It calls `review_service.committee_decision(call.rt, application_id, upheld, ..., by=call.user["user_id"])`.
- Problem: The body has no field for the deciding users. The only user is the caller, and the caller can be the underwriter who made the denial.
- Test: u-uw1 denies application A, and A goes to `under_review`. u-uw1 sends `POST /api/v1/applications/A/review/decision` with `{"upheld": true, "reasons": ["repayment_capacity"]}`. Required: a refusal (the decider is excluded), and an accepted call stores a payload that lists the deciding users. The code gives 200, and the payload has no deciding users.
- Confidence: medium

### R9 A read of the restricted store through `facts.get`, `facts.history` or `monitoring.get` with no `party_id` is refused without an access log row

- Kind: code
- Specification: MI-2 (3.8): "Read access is limited to compliance reporting roles, and every read is logged." Architecture 13.1: the store "refuses and writes the access log (MI-2, acceptance test AT-22). So an attempt through the API is logged like an attempt through a screen." AT-22: "the access attempt by a non-compliance role is logged".
- Code: `src/los/operations/facts.py`, `_target`: `if definition.restricted: raise NotFound(...)`. This runs before any call to `los.monitoring`, for `facts.get` and `facts.history`. `src/los/operations/monitoring.py`, `get_monitoring`: `if not party_id: raise BadRequest(...)`, before `monitoring.read`.
- Problem: An attempt to read `monitoring_information` through the generic fact operations, or without a party, gives 404 or 400 and writes no `access_log` row. The operation tests the restriction itself, so the store does not log the attempt.
- Test: As u-uw1, send `GET /api/v1/entities/monitoring_information/<row id>/facts`. Required: no value returned, and one new `access_log` row with `allowed = 0` for u-uw1. The code gives 404 and no new row. Also send `GET /api/v1/applications/A/monitoring` with no query as u-uw1. Required: 403 `restricted` and a log row. The code gives 400 and no row.
- Confidence: high

### R10 The work list shows an internal warning or a "not before" date as the next deadline

- Kind: code
- Specification: DL-R1: "These are class O and must be labelled so; they are never reported as the legal deadline." 3.10 `DEADLINE.class`: M or O. 7.2 readings: `not_before` rows give the earliest date of a later act.
- Code: `src/los/operations/applications.py`, `list_applications`: `"SELECT due_at, deadline_rule_id FROM deadline WHERE application_id = ? AND status = 'open' AND due_at IS NOT NULL ORDER BY due_at, deadline_id LIMIT 1"`. It has no filter on `class` or on the method. `deadlines.list` and `notices.applicable` do filter `cls == "M"`.
- Problem: A warning row is due `deadline_warning_lead_days` before its legal row, so it always sorts first. `next_deadline` then shows the warning date under the legal rule ID. An open `not_before` row (DL-02, DL-05) is also shown as a deadline.
- Test: Application A is complete 2027-03-01 and has no decision. DL-08 (class M) is due 2027-03-31, and its class O warning is due 2027-03-26. Call `GET /api/v1/applications`. Required: `next_deadline = {"due_at": "2027-03-31", "deadline_rule_id": "DL-08"}`. The code gives `2027-03-26`.
- Confidence: high

### R11 `closing.consummate` checks G-05 against a consummation date that the client chooses, also a future date

- Kind: code
- Specification: G-05: "`earliest_consummation_date` reached". 6.2 EV-16: "Consummation: borrower becomes contractually obligated". DL-R2.
- Code: `src/los/operations/closing.py`, `consummate`: `day = call.body["consummation_date"]`, then `check(call.rt, "G-05", application_id, consummation_date=day)`, then `closing_workflow.consummate(..., consummation_date=day)`. Nothing compares `day` with `call.rt.clock.today()`.
- Problem: A closer who enters the earliest date passes the waiting-period blocker on a day before that date.
- Test: The clock is 2027-03-10 and the earliest consummation under DL-05 is 2027-03-12. As u-closer, send `POST /api/v1/applications/A/consummate` with `{"consummation_date": "2027-03-12"}`. Required: 409 `gate_blocked` (`G05_BEFORE_EARLIEST`) or a refusal of a future date. The code passes the gate.
- Confidence: medium (the workflow may refuse a future date)

### R12 `reviews.schedule_committee` accepts a waiver of the 15-day meeting notice that the specification does not have

- Kind: code
- Specification: DL-20: "Tell applicant when the committee will meet ... At least 15 CD before the meeting". 7.2 and 6.2 name no waiver for DL-20. P-7: "The institution gives 15 days of notice of the meeting."
- Code: `src/los/operations/reviews.py`, `schedule_committee`: `body={"meeting_date": "Date", "applicant_waived_notice": "Bool?"}` and `applicant_waived_notice=bool(call.body.get("applicant_waived_notice", False))`. The docstring says: "403 `control` when the date leaves less than the notice period and the applicant did not agree".
- Problem: A meeting with less than 15 days of notice is accepted on a flag that any user sets, with no evidence of the agreement of the applicant.
- Test: A is `under_review` and the clock is 2027-05-10. Send `POST /api/v1/applications/A/review/committee` with `{"meeting_date": "2027-05-15", "applicant_waived_notice": true}`. Required by the text of DL-20: 403 `control`. The code gives 200. If a waiver is intended, the specification must name it (kind `specification`).
- Confidence: medium

### R13 Derived values are not derived again when their inputs change through `facts.record` or `add_child`

- Kind: code
- Specification: F-4: "When a fact changes, every determination that used it is re-evaluated". 3.7: `finance_charge` and `origination_charge_for_eir` are derived from `paid_by` and `paid_to_category`. AR-14: "`gross_cash_farm_income` is derived from the agricultural income lines ... The system derives it when the lines are recorded."
- Code: `src/los/operations/applications.py`, `add_child`: `if child == "fee": pricing_service.derive_fee_flags(rt, child_id, by=by)`. There is no counterpart for `income_line`. `src/los/operations/facts.py`, `record_facts` calls only `fact_service.record_facts(...)`, with no fee-flag or income derivation.
- Problem: When `paid_to_category` of a fee changes through `facts.record`, the fee flags keep the old value, which changes the APR and the EIR. When an agricultural `income_line` is added or changed, `gross_cash_farm_income` is not derived, unless the service does it by a listener.
- Test (1): Fee F has `paid_to_category = creditor` (`finance_charge = true`). Send `POST /entities/fee/F/facts` with `{"values": {"paid_to_category": "third_party"}, "source": "document", "change_reason": "c"}`. Required: `finance_charge` becomes `false`.
- Test (2): Send `POST /entities/financial_statement/FS/children/income_line` with `{"values": {"amount": "200000.00", "agricultural": "true"}, "source": "document"}`. Required: `financial_statement.gross_cash_farm_income` equals `200000.00`.
- Confidence: low (the service `record_facts` may hold these derivations)

### R14 `decode_values` accepts a JSON `true` for any type and the text `Unknown` for any type

- Kind: code
- Specification: Architecture 5: `Unknown` is a value of `Tri` only. A `Tri` is the text `Y`, `N` or `Unknown`; a `Bool` is JSON `true` or `false` (13.1). DT-1.
- Code: `src/los/operations/applications.py`, `decode_values`: `if isinstance(text, bool) or (isinstance(text, int) and attr.type in ("Int", "Year")): decoded[attribute] = text`, and `decoded[attribute] = text if text == UNKNOWN else decode(text, attr.type)`. `facts.record` has the same `UNKNOWN` bypass.
- Problem: A Python `True` reaches a `Tri` attribute (such as `in_sfha` or `has_structure`) or a `Money` attribute with no decode. `Unknown` reaches a `Money`, `Date` or `Code` attribute. A rule can then read a `Tri` as a boolean, which is not `Y`, `N` or `Unknown`.
- Test: Send `POST /entities/collateral/C/children/flood_determination` with `{"values": {"in_sfha": true}, "source": "document"}`. Required: 422 `invalid_fact`. Send `POST /entities/fee/F/facts` with `{"values": {"amount": "Unknown"}, "source": "document", "change_reason": "c"}`. Required: 422 `invalid_fact`.
- Confidence: medium (`FactStore.set` may refuse the value later)

### R15 No operation makes a document or requests verification documents, so G-02 and the evidence documents can not be used through the API

- Kind: code
- Specification: G-02: "Requiring verification documents from a consumer (TRID loans)" needs "Loan Estimate provided". 3.10 `DOCUMENT`. 7.2: "the evidence of the act is a document or note on the event". DL-R3 refuses a document of type `preprinted_waiver_form`. Architecture 13: "A client that speaks HTTP and JSON can do each thing that a person can do".
- Code: No module in `src/los/operations/` registers a `documents.*` operation or a document request. `document` has no parent, so `add_child` can not make one. `facts.record` needs an existing row (`_target`). G-02 is run only by `gates.check`, which changes nothing.
- Problem: G-02 is not a hard stop before any act. A client can not create the documents that `supporting_document_id`, `signing_authority_evidence` and `evidence_document_ids` must point to.
- Test: Call `GET /api/v1/operations`. Required: an operation that records a document and an operation that requests verification documents. The second gives 409 G-02 before the Loan Estimate is provided. The code has neither.
- Confidence: medium

### R16 The query `hmda.quarter` (GET) writes the register rows

- Kind: code
- Specification: Architecture 13.1: "`GET` for a query. A query changes no business data." G-08 reads the validated register rows.
- Code: `src/los/operations/hmda.py`, `hmda_quarter`: `@operation("hmda.quarter", "GET", ...)`. The docstring says "An open quarter is built again and stored", and the code calls `hmda.build_quarter(call.rt, quarter, by=..., user_roles=...)`.
- Problem: A GET changes the rows that the lock gate reads. A read by a client changes what G-08 passes.
- Test: Before and after `GET /api/v1/reports/hmda/2027Q1` as u-comp on an open quarter with a new final action, read `SELECT COUNT(*) FROM hmda_register_row WHERE quarter = '2027Q1'`. Required: the count does not change, and a POST command builds the rows. The code changes it.
- Confidence: high

### R17 The error mapping differs from the table: G-04 through `notices.send` gives 403 `control`, and `invalid_fact` has empty `fields`

- Kind: code
- Specification: Architecture 13.1: "A gate blocks ... 409 `gate_blocked` ... `blockers`". "A `FactError` ... 422 `invalid_fact` ... `fields`: attribute to message".
- Code: `src/los/operations/notices.py`, `send_notice` calls `kind.send(...)` (`_n01_send` → `decision_service.send_notice_of_action`) and does not convert a `ControlError` with `"G-04"` into `GateBlocked`. `decisions.send_notice` does convert it. `src/los/operations/registry.py`, `outcome_for_error`: `return error_outcome(422, "invalid_fact", error.message, fields={})`.
- Problem: The same G-04 refusal gives 409 with blockers through `decisions.send_notice` and 403 with no blockers through `notices.send`. A screen can not show the specification IDs. A `FactError` never names its attribute in `fields`.
- Test: Take an adverse decision with no reviewer and send `POST /applications/A/notices/N-01/send`. Required: 409 `gate_blocked` with a G-04 blocker. The code gives 403 `control`. Send `facts.record` with `{"values": {"requested_amount": "12.345"}}`. Required: `fields` has `credit_request.requested_amount`. The code gives `{}`.
- Confidence: high

### R18 The work list chooses the principal applicant against the rule of the architecture

- Kind: code
- Specification: Architecture 9: "The principal applicant of an application is the party of `notice_recipient_party_id`. When that fact is absent, it is the party of the first `application_party` row (in ID order) with the role `applicant` or `borrower`."
- Code: `src/los/operations/applications.py`, `list_applications`: `if current_values(call, "application_party", link["id"]).get("role") == "applicant":`.
- Problem: The code does not read `notice_recipient_party_id` and does not accept the role `borrower`.
- Test: Application A has rows ap1 (role `borrower`, party P1) and ap2 (role `applicant`, party P2), and `notice_recipient_party_id` is P2. Required: `principal_applicant` is the legal name of P2. Remove the fact: required, P1. The code gives P2 in both cases, and null when only `borrower` rows exist.
- Confidence: high

### R19 The specification does not say which role may do which act

- Kind: specification
- Specification: Architecture 12 lists the roles. 7.2 says "A user with the role of the act". 3.9 names an "approver" and an "authority" for an override, and only 3.7 names a role (compliance, for fee flags). 3.11, P-7 and IC-2 name separations but no roles for booking, the committee decision, the confirmation of reasons, the approval of a compensating control or the notices.
- Code: `loans.book`, `reviews.*`, `decisions.confirm_reasons`, `decisions.send_notice`, `decisions.record_compensating_control`, `decisions.approve_compensating_control`, `determinations.approve_override`, `deadlines.record_condition`, `valuations.*` and `notices.send` have no `roles`. Every user can call them.
- Problem: No test can show which role is correct, so each open operation is a guess. The specification needs a table of each act (and each condition event of 7.2) with its role and with the second-person rule that applies.
- Test: None until the table exists. Then one test for each act: a user without the role gets 403 `role`.
- Confidence: high

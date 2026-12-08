---
id: c02-operation-roles
spec_ids: ["IC-1", "IC-2", "MI-2"]
kind: gap
status: applied
---
## What the specification says

Section 7.4 gives the roles of these acts: a plain condition event, a waiver of a waiting period, an override of a rule result, the committee decision, the delivery of a notice and a compensating control. It says that each other condition event gets its roles when the institution fills the table. IC-1 and IC-2 apply to each act.

## The problem

The specification names no role for most acts that change data. Examples are the booking of a loan, a valuation, a change of a fact and the answer of the applicant. Without a role, each signed-in user can do each of these acts.

## What this step did (the working assumption, the more restrictive reading)

Each operation that changes data now names its roles. A role is an added check. It replaces no control.

In this table, "staff" is each role but `appraiser` and `examiner`.

| Operations | Roles | Reason |
| --- | --- | --- |
| `loans.book` | `closer` | The closer prepares and records the closing. This is the narrowest reading. |
| `applications.create`, `.add_party`, `.add_credit_request`, `.add_collateral`, `.intent_to_proceed`, `.mark_incomplete`, `.items_supplied`, `.withdraw`; `documents.request_verification`; `parties.add_relationship` | `loan_officer`, `customer_service_rep` | Data entry. |
| `documents.record`; `monitoring.record`; `reviews.request`, `.request_evaluation`, `.evaluator_list_sent`, `.evaluator_engaged` | `loan_officer`, `customer_service_rep`, `compliance` | The person who takes the application records these. |
| `notices.send`, `.record_receipt`; `decisions.send_notice`, `.record_notice_receipt` | `loan_officer`, `customer_service_rep`, `compliance` | Section 7.4 names `loan_officer` and `compliance`. The institution adds the representative. |
| `applications.add_child` | `loan_officer`, `customer_service_rep`, `underwriter` | Data entry and the financial analysis. |
| `facts.record` | `loan_officer`, `customer_service_rep`, `underwriter`, `compliance` | Data entry. A compliance user can correct a derived flag. |
| `determinations.run`, `.request_override`; `tasks.close`; `decisions.record_compensating_control` | staff | A request or a repeat of a calculation. The approval has its own roles. |
| `decisions.approve_compensating_control` | `compliance` | Section 7.4. |
| `decisions.confirm_reasons` | `underwriter`, `approver`, `compliance` | A second user who can read a credit file. |
| `decisions.accept_counteroffer`, `.reject_counteroffer`, `.accept_commitment`, `.commitment_not_accepted` | `loan_officer`, `customer_service_rep` | They record the answer of the applicant. |
| `valuations.order` | `loan_officer`, `customer_service_rep` | IC-2: the user who orders does not decide. |
| `valuations.rely_on` | `underwriter`, `approver` | The user who analyses the credit chooses the value. |
| `valuations.complete` | `appraiser`, `loan_officer`, `customer_service_rep` | Only the appraiser who is the evaluator of the order completes the kinds `appraisal` and `valuation`, and a valuation with no kind. The other two roles complete the other kinds. |
| `reviews.schedule_committee` | `approver`, `compliance` | Preparation of the committee. |
| `reviews.committee_decision` | `approver` | Section 7.4. The institution wished to add `compliance`. This step did not, because the specification wins. |

`facts.record` refuses the value, the kind, the completion time and the evaluator of a valuation. Thus it does not go around the rule of `valuations.complete`.

A user whose only role is `appraiser` reads the users, the system data and the catalog, and no other record. A request for monitoring information goes to the store, which refuses it and writes it to the access log (MI-2). The `examiner` reads what staff reads, but no monitoring values.

## Proposed change to the specification

Add the acts of the table to section 7.4, with these roles. Say that an appraisal is completed only by the appraiser who is the evaluator of the order. Say whether `compliance` can record a committee decision.

## Resolution

Applied in revision 3. Section 7.4 holds the acts and the roles that the product enforces, as a working answer of the institution (P-13, D-2). No separation of duties changed.

The committee decision stays with `approver` only. The role matrix of the plan names `compliance` too, but section 7.4 did not, and this step did not widen it. Owner to decide, if the owner wants a change: (a) keep `approver` only; (b) add `compliance`, with delegation under IC-1.

# Role matrix: who may call which operation

This file belongs to decision D-2 of `decisions.md`. Step `c02-operation-roles` builds it. A later step that adds an operation gives the operation its roles in the same way.

Short names in this file:

- `LO` = `loan_officer`, `CSR` = `customer_service_rep`, `CA` = `underwriter` (label: Credit Analyst), `AP` = `approver`, `APR` = `appraiser`, `CL` = `closer`, `FA` = `funding_authorizer`, `FR` = `funding_releaser`, `CO` = `compliance`, `EX` = `examiner`, `AD` = `administrator`.
- `STAFF` = each role but `examiner` and `appraiser`.

## Rules

1. An operation with the method `GET` keeps its roles of today, with two changes. The examiner reads each `GET` that a staff role reads, but not the values of the monitoring information (`monitoring.get`). The appraiser reads only the operations of the appraiser desk (step `c07-appraiser-desk`), `users.*`, `system.*` and the catalog.
2. An operation with the method `POST` names one role or more. A test fails when a `POST` operation has no role.
3. The registry refuses each `POST` for a user whose roles are all read-only. Today only `examiner` is read-only.
4. The specification wins. If a test of the repository or a case of the system test shows that the specification gives an act to a role that this file does not name, add the role and write it in the record of the step.

## Operations that have roles today

Keep the roles of today. Add `CSR` to these operations of data entry:

| Operation | Roles after the step |
| --- | --- |
| `applications.create`, `applications.add_party`, `applications.add_credit_request`, `applications.add_collateral` | LO, CSR |
| `applications.intent_to_proceed`, `applications.mark_incomplete`, `applications.items_supplied`, `applications.withdraw` | LO, CSR |
| `documents.record` | LO, CSR, CO |
| `documents.request_verification`, `parties.add_relationship` | LO, CSR |
| `applications.price`, `applications.mark_complete`, `fees.charge`, `deadlines.record_condition` | LO (no change) |

Each other operation that has roles today keeps them.

## Operations that are open to each user today

| Operation | Roles after the step | Reason |
| --- | --- | --- |
| `applications.add_child` | LO, CSR, CA | Data entry and the financial analysis. |
| `facts.record` | LO, CSR, CA, CO | Data entry; a compliance user may correct a derived flag (specification section 3.4). |
| `determinations.run`, `determinations.request_override` | STAFF | The approval of an override keeps its roles (AP, CO). |
| `tasks.close` | STAFF | |
| `valuations.order` | LO, CSR | IC-2: the user who orders does not decide. |
| `valuations.complete` | APR, LO, CSR | The service lets only the appraiser who is the evaluator of the order complete a valuation of the kind `appraisal` or `valuation`. LO and CSR complete the kinds `applicant_estimate`, `purchase_price` and `avm`. |
| `valuations.rely_on` | CA, AP | The user who analyses the credit chooses the value. |
| `notices.send`, `notices.record_receipt`, `decisions.send_notice`, `decisions.record_notice_receipt` | LO, CSR, CO | Specification section 7.4 names LO and CO. D-1 adds CSR. |
| `monitoring.record` | LO, CSR, CO | The person who takes the application collects the information. |
| `decisions.confirm_reasons` | CA, AP, CO | The service keeps the rule that the user is not in `decided_by`. |
| `decisions.accept_counteroffer`, `decisions.reject_counteroffer`, `decisions.accept_commitment`, `decisions.commitment_not_accepted` | LO, CSR | They record the answer of the applicant. |
| `decisions.record_compensating_control` | STAFF | The request. |
| `decisions.approve_compensating_control` | CO | Specification section 7.4. |
| `reviews.request`, `reviews.request_evaluation`, `reviews.evaluator_list_sent`, `reviews.evaluator_engaged` | LO, CSR, CO | |
| `reviews.schedule_committee`, `reviews.committee_decision` | AP, CO | |
| `loans.book` | CL | The specification names no role. The closer is the more restrictive reading. Write this in the issue file of the step. |

If the list of `GET /api/v1/operations` holds a `POST` operation that this file does not name, give it `STAFF` and write it in the record.

# The product with no screens: the API

The product works with no screens. A client that speaks HTTP and JSON can do each thing that a person can do in the browser. This page explains how, and lists each operation.

## What an operation is

An operation is one thing that a client can do. It is a function in `src/los/operations/` with the decorator `@operation`. It has a name (`applications.create`), a method (`GET` for a query, `POST` for a command), a path, the roles that may call it and the fields of its body.

An operation is thin. It reads the call, calls one service or process function, and returns the result. It holds no rule and no threshold.

## Why the screens cannot do more than the API

Three rules make the API and the screens equal. The script `python3 scripts/check_api_parity.py` proves them from the source text:

1. Each thing that a client can do is one operation in `src/los/operations/`.
2. The API in `src/los/api/` gives one HTTP route to each operation. It holds no logic.
3. The screens in `src/los/web/` reach the product only through operations. A screen module does not import the database.

A screen that needs new data or a new act gets a new operation first, with a test in `tests/api/` that uses no screen. The parity check fails if a screen goes around this rule.

## Serve the API alone

```bash
python3 scripts/dev.py los load
python3 scripts/dev.py los serve-api
```

The server listens on `http://127.0.0.1:8000`. Use `--db`, `--host` and `--port` to change the defaults. The API is under `/api/v1`.

- `GET /api/v1/operations` lists each operation. No user is needed.
- `GET /api/v1/openapi.json` is the OpenAPI document.
- `GET /api/docs` is the Swagger page. See below.
- `python3 scripts/dev.py los serve` serves the screens and the same API on one port.

## Compliance file evidence review

`GET /api/v1/applications/{application_id}/compliance-file` includes `head.audit`. `comparisons` lists the supported same-source rate-spread checks with request, source fact and determination IDs, values, and record times. It also compares a uniquely scoped consummation event with the one loan's consummation fact. A locked HMDA comparison also gives the quarter, build time and lock time. A `conflict` means the retained values differ; it does not choose the correct value or state a legal violation. `missing_evidence` lists recorded missing facts, and `not_run` gives checks with no comparable evidence or no current configured determination. `citation_review` lists duplicate citation strings and strings that the citation resolver could not link. An unresolved string is not necessarily invalid. This section reads no monitoring values and does not change a regime mark.

## The OpenAPI document and the Swagger page

Both `los serve` and `los serve-api` give these:

- The Swagger page is at `http://127.0.0.1:8000/api/docs`. Its files come from the product. It loads nothing from another host.
- The OpenAPI document is at `/api/v1/openapi.json`. The file `docs/openapi.json` is the same document as a file.

To choose the acting user on the Swagger page, select the button "Authorize". Type the ID of a demonstration user, for example `u-officer`. The page then sends it in the header `X-LOS-User`.

For each operation, the document gives the tag, the roles, the parameters, the body schema with one example and the error answers. The extension `x-los-roles` has the role codes. The extension `x-los-public` is `true` when no user is needed.

**A limit:** an answer with the status 200 has an open schema (an object). An operation does not declare the form of its result. The description of the operation says the form in words.

## Keep these documents current

Do this after a change to an operation: a new one, a path, a role, a body field or a summary.

```bash
python3 scripts/dev.py run -- python scripts/gen_api_docs.py
```

Then commit `docs/openapi.json` and `docs/api.md` with the change. The served document comes from the registry, thus it is always current. The two files are copies. The option `--check` finds a stale copy.

## Call one operation with no server

```bash
python3 scripts/dev.py los api list
python3 scripts/dev.py los api call applications.list --user u-officer
python3 scripts/dev.py los api call gates.check --user u-officer --path application_id=s01-app-1 --path gate_id=G-05
```

`los api call` runs the operation in the same process and prints `{"status": ..., "data": ...}`. The exit code is 0 for status 200. Use `--path key=value`, `--query key=value` and `--body JSON` for the inputs, and `--db` for the database file.

## The acting user

An API client names the acting user in the request header `X-LOS-User`. The value is the ID of a demonstration user, for example `u-officer`. `GET /api/v1/users` lists them with their roles.

**This is not authentication.** The header is a claim. Any client can send any value. A real system must replace it. See `docs/extending.md`.

## How values travel

| Kind | Form in JSON | Example |
| --- | --- | --- |
| Money, rate, ratio | Text. Never a JSON number with a fraction. | `"1250.50"` |
| Date | ISO text | `"2027-03-01"` |
| Timestamp | ISO text with an offset | `"2027-03-01T09:30:00-06:00"` |
| `Tri` | Text: `Y`, `N` or `Unknown` | `"Unknown"` |
| `Bool` | JSON `true` or `false` | `true` |
| `Int` | JSON integer | `12` |

The API refuses a number with a fraction at any depth, with the error `bad_request`. A binary float cannot hold a money value without error. A `Tri` value of `Unknown` is a value. It is never changed to `N`.

## Results and errors

| Case | Status | `error.code` | More fields of `error` |
| --- | --- | --- | --- |
| Success | 200 | (no `error`; the body is the result) | |
| The body is not a JSON object, has an unknown field, lacks a required field, or holds a number with a fraction | 400 | `bad_request` | `fields`: field to message |
| No user, or a user that does not exist | 401 | `no_user` | |
| The user lacks the role | 403 | `role` | |
| A control refuses (authority, separation of duties) | 403 | `control` | `spec_ids` |
| The restricted store refuses (MI-2). The store writes its access log first. | 403 | `restricted` | |
| The operation or the thing does not exist | 404 | `not_found` | |
| The state diagram does not allow the act | 409 | `workflow` | |
| A gate blocks | 409 | `gate_blocked` | `blockers`: each with `code`, `text`, `spec_id` |
| A fact is not valid, or a value does not decode to its type | 422 | `invalid_fact` | `fields`: attribute to message |

An error body is `{"error": {"code": ..., "message": ..., ...}}`. A program fault is not caught: it is a 500.

### A change of a fact needs a reason

`facts.record` keeps the history of each fact. To change a fact that has a value, give `change_reason` in the body. Without it, the operation refuses the call with the status 422 and the code `invalid_fact`. Then it stores no value of that call.

A first value needs no reason. A value that is equal to the current value changes nothing and needs no reason.

### One real answer: a blocked gate

This call tries to charge a fee on an application for which the rule AR-04 has not run. Gate G-01 blocks it. The call was run on the seed scenario `s01-rural-home`.

```bash
python3 scripts/dev.py los api call fees.charge --user u-officer --path application_id=s01-app-1 --body '{"credit_request_id": "s01-cr-1", "fee_type": "appraisal", "amount": "500.00"}'
```

The answer has the status 409:

```json
{
  "status": 409,
  "data": {
    "error": {
      "code": "gate_blocked",
      "message": "a gate blocks this act",
      "blockers": [
        {
          "code": "AR-04_MISSING",
          "text": "The determination AR-04 of 's01-cr-1' is not on file.",
          "spec_id": "AR-04"
        }
      ]
    }
  }
}
```

Each blocker names the specification ID behind it. A gate never raises for a business reason. It gives a list of blockers.

## RESPA evidence

`respa.record_evidence` records one dated staff attestation for the credit
request in the path. Supply a recorded `document_id`, an `as_of_date`, and
an `evidence` object with a `source`. The `kind` selects one evidence category.

- Use `property` for reviewed `liens`. Each item names its request's
  `collateral_link_id` and `collateral_id`, its `mode`, and the material facts
  for that mode. For example, a documented existing one-family home uses
  `present` and `structure_type: one_to_four`. Set
  `all_security_documented` only after reviewing all security.
- Use `lender` for the reviewed federal `limbs` or qualifying
  `contract_funding`. Name the actual maker or party, the source, and the
  facts for that lender or funding category.
- Use `transaction` for the reviewed type and facts for any specific
  exception. A standard purchase uses `kind: ordinary` in its evidence
  object.

The service supplies the recorder, request and version information. An
attestation is not document authentication or proof of notice delivery. Use
the determination details to review the coverage result and its separate
disclosure route.

## The example client

`examples/headless_client.py` is a small client that uses the standard library only. It reads the system, lists the operations, takes an application, adds a party and reads the deadlines. See `examples/README.md`. The test `tests/api/test_headless_scenario.py` takes one loan from first contact to booking with HTTP calls to the API only.

## The operations

This table is the output of `python3 scripts/check_api_parity.py table`. Do not edit it by hand: run `scripts/gen_api_docs.py` (see "Keep these documents current"). The check `python3 scripts/check_api_parity.py --docs` fails if the table is stale.

<!-- operations:begin (scripts/gen_api_docs.py) -->
| Operation | Method | Path | Roles | Body | Summary |
| --- | --- | --- | --- | --- | --- |
| `applications.add_child` | POST | `/api/v1/entities/{entity}/{entity_id}/children/{child_entity}` | loan_officer, customer_service_rep, underwriter | `values`: Object, `source`: Code, `as_of_date`: Date?, `verification_status`: Code?, `supporting_document_id`: Id? | Make a child entity row of a parent row with its first facts |
| `applications.add_collateral` | POST | `/api/v1/credit-requests/{credit_request_id}/collateral` | loan_officer, customer_service_rep | `collateral`: Object, `link`: Object, `source`: Code? | Add a collateral to a credit request |
| `applications.add_credit_request` | POST | `/api/v1/applications/{application_id}/credit-requests` | loan_officer, customer_service_rep | `facts`: Object, `purposes`: List, `source`: Code? | Add a credit request with its purposes |
| `applications.add_party` | POST | `/api/v1/applications/{application_id}/parties` | loan_officer, customer_service_rep | `party_id`: Id?, `party`: Object?, `role`: Code, `liability`: Code, `signs_note`: Bool, `source`: Code? | Put a party on an application |
| `applications.assign` | POST | `/api/v1/applications/{application_id}/assignment` | loan_officer, customer_service_rep, compliance | `assigned_officer_user_id`: Text?, `assigned_csr_user_id`: Text?, `change_reason`: Text? | Set the loan officer and the representative of an application |
| `applications.create` | POST | `/api/v1/applications` | loan_officer, customer_service_rep | `channel`: Code, `received_at`: Timestamp? | Take a new application |
| `applications.get` | GET | `/api/v1/applications/{application_id}` | any user |  | Get the overview of one application |
| `applications.intent_to_proceed` | POST | `/api/v1/applications/{application_id}/intent-to-proceed` | loan_officer, customer_service_rep | `method`: Code, `who`: Text | Record that the applicant wants to proceed |
| `applications.items_supplied` | POST | `/api/v1/applications/{application_id}/items-supplied` | loan_officer, customer_service_rep | `items`: List? | Record that the applicant supplied the missing items |
| `applications.list` | GET | `/api/v1/applications` | any user |  | List the applications with status and next deadline |
| `applications.mark_complete` | POST | `/api/v1/applications/{application_id}/complete` | loan_officer |  | Mark an application complete and start underwriting |
| `applications.mark_incomplete` | POST | `/api/v1/applications/{application_id}/incomplete` | loan_officer, customer_service_rep | `missing_items`: List | Mark an application incomplete and list the missing items |
| `applications.party_contacts` | GET | `/api/v1/applications/{application_id}/party-contacts` | customer_service_rep, examiner |  | Read party contact data |
| `applications.price` | POST | `/api/v1/credit-requests/{credit_request_id}/pricing` | loan_officer | `terms`: Object, `change_reason`: Text? | Store the pricing terms of a credit request |
| `applications.recorded_items` | GET | `/api/v1/applications/{application_id}/recorded-items` | any user |  | List recorded items of an application |
| `applications.withdraw` | POST | `/api/v1/applications/{application_id}/withdraw` | loan_officer, customer_service_rep |  | Record that the applicant withdrew |
| `catalog.code_set` | GET | `/api/v1/catalog/code-sets/{code_set}` | any user |  | List the codes of one code set |
| `catalog.entities` | GET | `/api/v1/catalog/entities` | any user |  | List the entities of the catalog |
| `catalog.entity` | GET | `/api/v1/catalog/entities/{entity}` | any user |  | Get the attributes of one entity |
| `citations.resolve` | GET | `/api/v1/citations/resolve` | any user |  | Find official sources for a citation |
| `classification.record` | POST | `/api/v1/credit-requests/{credit_request_id}/classifications` | loan_officer, underwriter | `classifications`: Object, `change_reason`: Text? | Record dated local classifications |
| `clock.set` | POST | `/api/v1/clock` | administrator | `now`: Timestamp?, `advance_days`: Int?, `clear`: Bool? | Set, move or clear the demonstration clock (give exactly one of the three fields) |
| `closing.consummate` | POST | `/api/v1/applications/{application_id}/consummate` | closer | `consummation_date`: Date | Consummate the loans of an application |
| `closing.get` | GET | `/api/v1/applications/{application_id}/closing` | any user |  | The blockers of gate G-05 and the approved terms beside the executed terms |
| `closing.record_executed_terms` | POST | `/api/v1/credit-requests/{credit_request_id}/executed-terms` | closer | `terms`: Object | Record the terms of the executed documents |
| `closing_groups.get` | GET | `/api/v1/applications/{application_id}/closing-groups/{group_id}` | loan_officer, customer_service_rep, compliance, examiner |  | Read one planned closing group revision |
| `closing_groups.list` | GET | `/api/v1/applications/{application_id}/closing-groups` | loan_officer, customer_service_rep, compliance, examiner |  | List planned closing group revisions |
| `closing_groups.record` | POST | `/api/v1/applications/{application_id}/closing-groups` | loan_officer, compliance | `borrower_party_id`: Id, `closing_date`: Date, `closing_evidence`: Text, `members`: List, `costs`: List, `replaces_group_id`: Id?, `status`: Text?, `actual_document_id`: Id? | Record a planned closing group and its allocated costs |
| `compliance_file.get` | GET | `/api/v1/applications/{application_id}/compliance-file` | any user |  | Show the compliance file of an application: each regime with its proof |
| `compliance_review.get` | GET | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/compliance-review` | loan_officer, examiner |  | Request an independent review of one credit request |
| `credit_reports.list` | GET | `/api/v1/parties/{party_id}/credit-reports` | any user |  | List the credit reports of a party |
| `credit_reports.pull` | POST | `/api/v1/parties/{party_id}/credit-reports/pull` | loan_officer, customer_service_rep | `permissible_purpose`: Code, `application_id`: Id, `credit_request_id`: Id? | Get a credit report from the simulated credit bureau |
| `d15.record_worksheet` | POST | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/d15-worksheet` | underwriter, compliance | `evidence`: Object | Record a dated D15 aggregate-credit worksheet |
| `d15.review_screen` | POST | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/d15-review` | underwriter, compliance | `judgment`: Text | Record an independent D15 limited screen |
| `d15.status` | GET | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/d15-status` | underwriter, compliance, examiner |  | Read the limited D15 screen and required review |
| `deadlines.list` | GET | `/api/v1/applications/{application_id}/deadlines` | any user |  | List the legal deadlines, the internal warnings and the conditions of an application |
| `deadlines.record_condition` | POST | `/api/v1/applications/{application_id}/conditions` | loan_officer | `condition`: Code, `note`: Text?, `evidence_document_id`: Id?, `deadline_id`: Int?, `provider_list`: Object? | Record that a condition before an act is met |
| `decisions.accept_commitment` | POST | `/api/v1/applications/{application_id}/commitment/accept` | loan_officer, customer_service_rep |  | The applicant accepted the commitment |
| `decisions.accept_counteroffer` | POST | `/api/v1/applications/{application_id}/counteroffer/accept` | loan_officer, customer_service_rep |  | The applicant accepted the counteroffer |
| `decisions.approve_compensating_control` | POST | `/api/v1/compensating-controls/{control_id}/approve` | compliance |  | Approve a request for a compensating control as another user |
| `decisions.commitment_not_accepted` | POST | `/api/v1/applications/{application_id}/commitment/not-accepted` | loan_officer, customer_service_rep |  | The applicant did not accept the commitment in time |
| `decisions.confirm_reasons` | POST | `/api/v1/decisions/{decision_id}/confirm-reasons` | underwriter, approver, compliance |  | Confirm the adverse reasons of a decision against the file |
| `decisions.get` | GET | `/api/v1/applications/{application_id}/decision` | any user |  | The decision on file with its reasons, its approver and the state of the notice of action |
| `decisions.record` | POST | `/api/v1/applications/{application_id}/decision` | underwriter, approver | `decision`: Text, `risk_rating`: Int, `reasons`: List?, `counteroffer_terms`: Object?, `counteroffer_expires_at`: Date?, `applicant_requested_lower_amount`: Bool?, `approved_terms`: Object?, `credit_report_ids`: List?, `credit_score_ids_by_report`: Object?, `decision_basis`: Text?, `credit_narrative`: Text?, `dti_reliance`: Object? | Record the credit decision |
| `decisions.record_compensating_control` | POST | `/api/v1/applications/{application_id}/compensating-controls` | loan_officer, customer_service_rep, underwriter, approver, closer, funding_authorizer, funding_releaser, compliance, administrator | `pair`: Text, `reason`: Text, `first_users`: List, `second_user`: Text | Ask for a compensating control for a duty pair that one user did |
| `decisions.record_notice_receipt` | POST | `/api/v1/applications/{application_id}/decision/notice-receipt` | loan_officer, customer_service_rep, compliance | `received_on`: Date | Record the day that the applicant received the notice of action |
| `decisions.reject_counteroffer` | POST | `/api/v1/applications/{application_id}/counteroffer/reject` | loan_officer, customer_service_rep |  | The applicant refused the counteroffer |
| `decisions.send_notice` | POST | `/api/v1/decisions/{decision_id}/notice` | loan_officer, customer_service_rep, compliance | `method`: Code | Send the notice of action (N-01) for a decision |
| `determinations.approve_override` | POST | `/api/v1/overrides/{override_id}/approve` | approver, compliance | `authority`: Text? | Approve an override as a second user |
| `determinations.get` | GET | `/api/v1/determinations/{determination_id}` | any user |  | Show one determination with the facts and parameters that the rule read |
| `determinations.list` | GET | `/api/v1/applications/{application_id}/determinations` | any user |  | List the current determination of each rule for an application |
| `determinations.refuse_override` | POST | `/api/v1/overrides/{override_id}/refuse` | approver, compliance | `reason`: Text | Refuse an override as a second user |
| `determinations.request_override` | POST | `/api/v1/determinations/{determination_id}/override` | loan_officer, customer_service_rep, underwriter, approver, closer, funding_authorizer, funding_releaser, compliance, administrator | `outcome`: Text, `reason`: Text | Ask to override a determination |
| `determinations.run` | POST | `/api/v1/applications/{application_id}/determinations/run` | loan_officer, customer_service_rep, underwriter, approver, closer, funding_authorizer, funding_releaser, compliance, administrator |  | Evaluate the rules of an application again |
| `disbursements.authorize` | POST | `/api/v1/applications/{application_id}/disbursements` | funding_authorizer | `loan_id`: Id, `amount`: Money, `payee`: Text, `payee_verification`: Text?, `purpose_allocation_id`: Id?, `nominal`: Bool? | Authorize a disbursement |
| `disbursements.change_payee` | POST | `/api/v1/disbursements/{disbursement_id}/payee` | funding_authorizer | `payee`: Text, `payee_verification`: Text, `reason`: Text | Change the payee of a disbursement that is not released |
| `disbursements.list` | GET | `/api/v1/applications/{application_id}/disbursements` | any user |  | The disbursements of an application with their state and the blockers of gate G-06 |
| `disbursements.release` | POST | `/api/v1/disbursements/{disbursement_id}/release` | funding_releaser |  | Release a disbursement |
| `documents.record` | POST | `/api/v1/documents` | loan_officer, customer_service_rep, compliance | `document_type`: Code, `source`: Text, `application_id`: Id? | Record a received document |
| `documents.request_verification` | POST | `/api/v1/applications/{application_id}/verification-requests` | loan_officer, customer_service_rep | `credit_request_id`: Id, `document_type`: Code | Request verification documents |
| `escrow.establish` | POST | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/escrow-accounts` | loan_officer, closer, compliance | `established_at`: Timestamp, `analysis_at`: Timestamp, `analysis_document_id`: Id, `account_document_id`: Id, `first_payment_date`: Date, `charges`: List, `loan_condition`: Bool, `mortgage_payment`: Money, `state_limit`: Money?, `document_limit`: Money?, `elected_cushion`: Money?, `payment_basis`: Text?, `other_monthly`: Money?, `payment_document_id`: Id? | Record an established escrow account and its analysis |
| `escrow.preview_statement` | GET | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/escrow-accounts/{account_event_id}/statement` | loan_officer, closer, compliance, examiner |  | Preview the initial escrow account statement |
| `escrow.record_settlement` | POST | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/escrow-settlements` | loan_officer, closer, compliance | `account_event_id`: Int, `settlement_at`: Timestamp, `settlement_document_id`: Id | Record actual settlement for an escrow account |
| `escrow.record_statement` | POST | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/escrow-statements` | loan_officer, closer, compliance | `account_event_id`: Int, `recipient_party_id`: Id, `provided_at`: Timestamp, `delivery_method`: Text, `statement_document_id`: Id, `delivery_document_id`: Id, `content_confirmed`: Bool | Record delivery of an initial escrow account statement |
| `events.list` | GET | `/api/v1/applications/{application_id}/events` | any user |  | List the event log of an application, newest first |
| `facts.get` | GET | `/api/v1/entities/{entity}/{entity_id}/facts` | any user |  | Get the current facts of one entity row |
| `facts.history` | GET | `/api/v1/entities/{entity}/{entity_id}/facts/{attribute}/history` | any user |  | Get each version of one fact, oldest first |
| `facts.record` | POST | `/api/v1/entities/{entity}/{entity_id}/facts` | loan_officer, customer_service_rep, underwriter, compliance | `values`: Object, `source`: Code, `as_of_date`: Date?, `verification_status`: Code?, `supporting_document_id`: Id?, `change_reason`: Text? | Record facts of one entity row with their source |
| `feedback.list` | GET | `/api/v1/feedback` | administrator, compliance |  | List the feedback of the testers |
| `feedback.record` | POST | `/api/v1/feedback` | loan_officer, customer_service_rep, underwriter, approver, appraiser, closer, funding_authorizer, funding_releaser, compliance, examiner, administrator | `kind`: Code, `page`: Text, `did`: Text?, `expected`: Text?, `happened`: Text? | Record the feedback of a tester about a page |
| `fees.charge` | POST | `/api/v1/applications/{application_id}/fees` | loan_officer | `credit_request_id`: Id, `fee_type`: Code, `amount`: Money, `payee_party_id`: Id?, `respa_fee_proposal`: Object?, `fee_evidence`: Object? | Charge a fee on a credit request |
| `flood.determination_completion_options` | GET | `/api/v1/applications/{application_id}/flood-determination-completion-options` | loan_officer, customer_service_rep, compliance, examiner |  | List flood determination completion evidence |
| `flood.order_evidence` | GET | `/api/v1/applications/{application_id}/flood-order-evidence/{deadline_id}` | loan_officer, compliance, examiner |  | Read current observed flood order evidence |
| `flood.record_determination_completion` | POST | `/api/v1/applications/{application_id}/flood-determination-completions` | loan_officer, compliance | `deadline_id`: Int, `flood_determination_id`: Id, `evidence_document_id`: Id | Record completion of a flood determination |
| `flood.record_notice_policy_review` | POST | `/api/v1/applications/{application_id}/flood-notice-policy-reviews` | compliance | `deadline_id`: Int, `document_id`: Id, `servicing`: Text, `servicer`: Text, `identified_at`: Timestamp?, `transmitted_at`: Timestamp?, `content_review`: Text, `comparison_review`: Text, `prompt_review`: Text?, `content_approved`: Bool, `comparison_complete`: Bool, `prompt_confirmed`: Bool? | Record flood notice servicing and content review |
| `flood.record_notice_timing_review` | POST | `/api/v1/applications/{application_id}/flood-notice-timing-reviews` | compliance | `deadline_id`: Int, `receipt_event_id`: Int, `closing_date`: Date, `document_id`: Id, `reason`: Text, `affirmative`: Bool | Record an independent flood notice timing review |
| `flood.record_order_evidence` | POST | `/api/v1/applications/{application_id}/flood-order-evidence` | loan_officer, compliance | `deadline_id`: Int, `completion_event_id`: Int, `order_document_id`: Id, `order_reference`: Text, `ordered_at`: Timestamp, `determined_at`: Timestamp | Record observed flood order and determination evidence |
| `flood.record_policy_dispute_review` | POST | `/api/v1/applications/{application_id}/flood-policy-dispute-reviews` | compliance | `credit_request_id`: Id, `policy_id`: Id, `document_id`: Id, `qualification`: Text, `dispute`: Text, `decision`: Text | Record a qualified flood policy dispute review |
| `flood.record_seller_assurance` | POST | `/api/v1/applications/{application_id}/flood-seller-assurances` | loan_officer, compliance | `deadline_id`: Int, `recipient_party_id`: Id, `transaction_kind`: Text, `seller_name`: Text, `notice_given_on`: Date, `assurance_received_on`: Date, `transaction_on`: Date, `document_id`: Id, `satisfactory`: Bool | Record a retained seller or lessor flood notice assurance |
| `gates.check` | GET | `/api/v1/applications/{application_id}/gates/{gate_id}` | any user |  | The result of one gate now: passed and the blockers |
| `gates.stop_advice` | GET | `/api/v1/gates/stop-advice` | loan_officer, customer_service_rep, underwriter, approver, closer, funding_authorizer, funding_releaser, compliance, examiner, administrator |  | Read suggested review steps for gate blockers |
| `guarantees.change` | POST | `/api/v1/applications/{application_id}/guarantees/{guarantee_id}/change` | loan_officer, underwriter | `values`: Object, `reason`: Text | Change documented guarantee terms |
| `guarantees.end` | POST | `/api/v1/applications/{application_id}/guarantees/{guarantee_id}/end` | loan_officer, underwriter | `end_date`: Date, `reason`: Text | Record the end of a guarantee |
| `guarantees.list` | GET | `/api/v1/applications/{application_id}/guarantees` | loan_officer, customer_service_rep, underwriter, approver, closer, compliance, examiner |  | List the guarantees for an application |
| `guarantees.record` | POST | `/api/v1/applications/{application_id}/guarantees` | loan_officer, underwriter | `credit_request_id`: Id, `provider_party_id`: Id, `protected_party_id`: Id, `values`: Object | Record a guarantee for a credit request |
| `hmda.build` | POST | `/api/v1/reports/hmda/{quarter}/build` | compliance |  | Store the register rows of an open quarter |
| `hmda.document_exclusion` | POST | `/api/v1/reports/hmda/{quarter}/exclusions` | compliance | `credit_request_id`: Id, `reason`: Text | Document why a credit request is not on the register |
| `hmda.exclusions` | GET | `/api/v1/reports/hmda-exclusions` | compliance, examiner |  | List documented HMDA exclusions |
| `hmda.external_submission` | GET | `/api/v1/reports/hmda/{year}/external-submission` | compliance, examiner |  | Read recorded evidence of an external annual submission |
| `hmda.lar_file` | GET | `/api/v1/reports/hmda-file/{year}` | compliance, examiner |  | Make the register file of a year in the layout of the filing guide |
| `hmda.lock` | POST | `/api/v1/reports/hmda/{quarter}/lock` | compliance |  | Lock the register of a quarter (gate G-08) |
| `hmda.quarter` | GET | `/api/v1/reports/hmda/{quarter}` | compliance, examiner |  | Read the register rows of a quarter |
| `hmda.quarters` | GET | `/api/v1/reports/hmda-quarters` | compliance, examiner |  | List the quarters of each year that has register rows |
| `hmda.record_external_submission` | POST | `/api/v1/reports/hmda/{year}/external-submission` | compliance | `submitted_at`: Text, `issuing_agency`: Text, `acknowledgment`: Text, `certifier`: Text, `supporting_document`: Text | Record an externally submitted annual register |
| `hmda.record_row_evidence` | POST | `/api/v1/reports/hmda/{quarter}/recorded-rows` | compliance | `credit_request_id`: Id | Record evidence of a stored register row |
| `hmda.record_year_scope` | POST | `/api/v1/reports/hmda-year-scope` | compliance | `institution_id`: Id, `year`: Year, `reporter`: Code, `fixture_evidence`: Text | Record synthetic HMDA institution-year scope |
| `hmda.record_year_submission` | POST | `/api/v1/reports/hmda-year-end/{institution_id}/{year}/external-submission` | compliance | `submitted_at`: Text, `issuing_agency`: Text, `acknowledgment`: Text, `certifier`: Text, `supporting_document`: Text | Record institution-year external submission evidence |
| `hmda.year_end` | GET | `/api/v1/reports/hmda-year-end/{institution_id}/{year}` | compliance, examiner |  | Read the synthetic institution-year event and draft deadline |
| `hvcre.reclassifications` | GET | `/api/v1/credit-requests/{credit_request_id}/hvcre-reclassifications` | loan_officer, customer_service_rep, underwriter, approver, closer, compliance, examiner |  | Read authorized HVCRE reclassification history |
| `hvcre.reclassify` | POST | `/api/v1/credit-requests/{credit_request_id}/hvcre-reclassification` | approver | `collateral_id`: Id, `completion_evidence`: Object, `cash_flow_evidence`: Object, `underwriting_criterion`: Object, `current_exposure`: Object, `weight_basis`: Object? | Record an HVCRE reclassification |
| `jobs.run_daily` | POST | `/api/v1/jobs/daily` | administrator | `today`: Date? | Run the daily job (missed deadlines, warnings, cure periods, counteroffers, escalations) |
| `loans.book` | POST | `/api/v1/loans/{loan_id}/book` | closer | `booked_terms`: Object, `classification`: Object | Book a loan |
| `loans.snapshot` | GET | `/api/v1/loans/{loan_id}/snapshot` | any user |  | The origination snapshot of a loan, as stored at booking |
| `mla_disclosure_draft.evidence_status` | GET | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/mla/disclosures/evidence-status` | loan_officer, underwriter, compliance, examiner |  | Inspect scoped military disclosure evidence |
| `mla_disclosure_draft.preview` | GET | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/mla/disclosures/preview` | loan_officer, underwriter, compliance, examiner |  | Preview a fictional MLA disclosure summary |
| `mla_disclosure_draft.record` | POST | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/mla/disclosures` | loan_officer, compliance | `party_id`: Id, `term_set_id`: Int, `written_document_id`: Id, `oral_document_id`: Id, `written_at`: Timestamp, `oral_at`: Timestamp, `retainable`: Bool, `mapr_statement`: Bool, `payment_description`: Bool, `scope_attested`: Bool, `method`: Text | Record staff-attested written and in-person MLA provision |
| `mla_disclosure_draft.regz_evidence` | POST | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/mla/disclosures/reg-z-evidence` | loan_officer, compliance | `party_id`: Id, `term_set_id`: Int, `disclosure_document_id`: Id, `acknowledgement_document_id`: Id, `content_version`: Text, `source_reference`: Text, `provided_at`: Timestamp, `disclosure_kind`: Text | Record separately provided Regulation Z evidence |
| `mla_disclosure_draft.tollfree` | POST | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/mla/disclosures/tollfree` | loan_officer, compliance | `party_id`: Id, `term_set_id`: Int, `written_document_id`: Id, `availability_document_id`: Id, `written_at`: Timestamp, `available_from`: Timestamp, `available_through`: Timestamp, `toll_free_number`: Text, `placed_number`: Text, `number_placement`: Text, `scope_attested`: Bool, `retainable`: Bool, `mapr_statement`: Bool, `payment_description`: Bool, `toll_free`: Bool, `reasonable_duration`: Bool | Record written and toll-free MLA disclosure evidence |
| `mla_draft.assess` | GET | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/mla` | loan_officer, customer_service_rep, underwriter, approver, closer, compliance, examiner |  | Inspect military lending evidence |
| `mla_draft.check` | POST | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/mla/checks` | loan_officer, underwriter, compliance | `party_id`: Id, `method`: Text, `result`: Text, `checked_at`: Timestamp, `source_document_id`: Id, `source_reference`: Text | Record military status source |
| `mla_draft.mapr_assessment` | GET | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/mla/mapr-assessment` | loan_officer, customer_service_rep, underwriter, approver, closer, compliance, examiner |  | Read the military lending rate assessment |
| `mla_draft.mapr_evidence` | POST | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/mla/mapr-evidence` | loan_officer, underwriter, compliance | `terms`: Object, `months`: Int, `fee_inventory`: List, `document_id`: Id, `source_reference`: Text, `advance_on`: Date | Record a documented MAPR schedule for review |
| `mla_draft.own_status` | POST | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/mla/own-status` | loan_officer, underwriter, compliance | `party_id`: Id, `authority`: Text, `order_start`: Timestamp, `order_end`: Timestamp, `source_document_id`: Id, `source_reference`: Text | Record a reviewed active-duty order |
| `mla_draft.purchase` | POST | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/mla/purchase` | loan_officer, underwriter, compliance | `collateral_link_id`: Id, `collateral_id`: Id, `purchase_date`: Text, `purchase_price`: Text, `cash_out`: Bool, `purpose`: Text, `source_document_id`: Id, `source_reference`: Text | Record secured purchase evidence |
| `mla_draft.spouse_status` | POST | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/mla/spouse-status` | loan_officer, underwriter, compliance | `party_id`: Id, `member_party_id`: Id, `relationship`: Text, `relationship_start`: Timestamp, `relationship_end`: Timestamp, `authority`: Text, `order_start`: Timestamp, `order_end`: Timestamp, `relationship_document_id`: Id, `order_document_id`: Id, `relationship_source_reference`: Text, `order_source_reference`: Text | Record staff-reviewed spouse and service evidence |
| `mla_draft.terms_evidence` | POST | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/mla/terms-evidence` | loan_officer, underwriter, compliance | `stage`: Text, `terms`: Object?, `term_set_id`: Int?, `document_id`: Id, `source_reference`: Text, `clauses`: Object | Record documented military lending contract clauses |
| `mla_draft.transaction` | POST | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/mla/transaction` | loan_officer, underwriter, compliance | `purpose`: Text, `financed_object`: Text, `secured_object`: Text, `cash_out`: Bool, `reg_z_disclosures_apply`: Bool, `consumer_credit`: Bool, `written_installment_count`: Int?, `written_agreement_document_id`: Id?, `title_evidence_document_id`: Id?, `source_document_id`: Id, `source_reference`: Text | Record credit scope evidence |
| `monitoring.access_log` | GET | `/api/v1/applications/{application_id}/monitoring/access-log` | compliance, examiner |  | Read the access log of the monitoring information of an application |
| `monitoring.get` | GET | `/api/v1/applications/{application_id}/monitoring` | any user |  | Read the monitoring information of one party (compliance only) |
| `monitoring.record` | POST | `/api/v1/applications/{application_id}/monitoring` | loan_officer, customer_service_rep, compliance | `party_id`: Id, `values`: Object | Record the monitoring information of one party |
| `monitoring.should_request` | GET | `/api/v1/applications/{application_id}/monitoring/request` | any user |  | Say whether the lender must ask for monitoring information |
| `names.resolve` | GET | `/api/v1/names` | any user |  | Give a short text for a person for each reference |
| `notices.applicable` | GET | `/api/v1/applications/{application_id}/notices` | any user |  | List the notices that apply to an application now |
| `notices.communication` | GET | `/api/v1/communications/{communication_id}` | any user |  | Show a stored communication exactly as it was sent |
| `notices.preview` | GET | `/api/v1/applications/{application_id}/notices/{notice_id}/preview` | any user |  | Show the text that a notice would have now |
| `notices.record_electronic_evidence` | POST | `/api/v1/applications/{application_id}/electronic-delivery-evidence` | loan_officer, customer_service_rep, compliance | `party_id`: Id, `kind`: Code, `occurred_at`: Timestamp, `evidence`: Object | Record electronic delivery evidence for one recipient |
| `notices.record_receipt` | POST | `/api/v1/communications/{communication_id}/receipt` | loan_officer, customer_service_rep, compliance | `received_on`: Date, `evidence`: Text?, `receipt_note`: Text? | Record that the recipient received a communication |
| `notices.send` | POST | `/api/v1/applications/{application_id}/notices/{notice_id}/send` | loan_officer, customer_service_rep, compliance | `recipient_party_id`: Id, `method`: Code, `valuation_id`: Id?, `credit_request_id`: Id?, `joint_recipient_party_id`: Id?, `revision_reason`: Text? | Send one notice and store the text as sent |
| `organizations.assign` | POST | `/api/v1/applications/{application_id}/organization` | loan_officer, customer_service_rep, compliance | `originating_institution_id`: Id, `originating_office_id`: Id, `change_reason`: Text? | Record the originating institution and office |
| `organizations.list` | GET | `/api/v1/organizations` | any user |  | List originating institutions and offices |
| `originators.correct` | POST | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/originator-corrections` | compliance | `quarter`: Text, `action_date`: Date, `prior_involvement_id`: Id, `prior_basis_fact_id`: Int, `successor_involvement_id`: Id, `successor_basis_fact_id`: Int, `prior_versions`: Object, `successor_versions`: Object, `source`: Text, `reason`: Text | Review an originator evidence correction |
| `originators.corrections` | GET | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/originator-corrections` | compliance, examiner |  | Read reviewed originator corrections |
| `originators.involvements` | GET | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/originator-involvements` | loan_officer, compliance, underwriter, approver, closer, customer_service_rep, examiner |  | Read originator involvement |
| `originators.profiles` | GET | `/api/v1/officers/{user_id}/originator-profile` | loan_officer, compliance, underwriter, approver, closer, customer_service_rep, examiner |  | Read attested originator profiles |
| `originators.record_involvement` | POST | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/originator-involvements` | loan_officer, compliance | `originator_user_id`: Id, `nmlsr_identifier`: Text?, `reporting_basis`: Object | Record documented originator involvement |
| `originators.record_profile` | POST | `/api/v1/officers/{user_id}/originator-profile` | compliance | `nmlsr_identifier`: Text, `assignment_evidence`: Object | Record attested originator profile |
| `parameters.approve` | POST | `/api/v1/parameter-changes/{change_id}/approve` | administrator |  | Approve a proposed change of a parameter (another user than the proposer) |
| `parameters.delegations` | GET | `/api/v1/delegations` | any user |  | List the table of delegated authority |
| `parameters.history` | GET | `/api/v1/parameters/{name}` | any user |  | List each version of one parameter |
| `parameters.list` | GET | `/api/v1/parameters` | any user |  | List each parameter with the value in force today |
| `parameters.propose` | POST | `/api/v1/parameters/{name}/changes` | administrator | `new_value`: Text, `effective_from`: Date, `source`: Text | Propose a new value of a parameter (a second administrator must approve it) |
| `parties.add_relationship` | POST | `/api/v1/parties/{party_id}/relationships` | loan_officer, customer_service_rep | `to_party_id`: Id, `values`: Object, `source`: Code? | Record a relationship from one party to another party |
| `parties.search` | GET | `/api/v1/parties` | any user |  | Find parties by a part of the legal name |
| `purpose_analysis.record` | POST | `/api/v1/credit-requests/{credit_request_id}/purpose-analysis` | loan_officer, underwriter | `confirm_previous`: Bool?, `conclusion`: Text?, `reasons`: Text? | Record or confirm the primary-purpose analysis |
| `regimes.dashboard` | GET | `/api/v1/regimes/dashboard` | any user |  | Show the compliance marks of each application |
| `regimes.status` | GET | `/api/v1/applications/{application_id}/regimes` | any user |  | Show the compliance mark of each regime of an application, with the reasons |
| `reports.board` | GET | `/api/v1/reports/board` | any user |  | Report to the board: overrides, exceptions, controls |
| `reports.catalog` | GET | `/api/v1/reports/catalog` | any user |  | List the reports of each regime and their receivers |
| `reports.classification` | GET | `/api/v1/reports/classification` | loan_officer, underwriter, approver, closer, compliance, examiner |  | Report original booked principal by activity |
| `reports.lineage` | GET | `/api/v1/lineage/{determination_id}` | any user |  | Trace a determination back to its facts, sources and documents |
| `reports.overrides` | GET | `/api/v1/reports/overrides-and-exceptions` | any user |  | List each override of a determination and each underwriting exception |
| `reports.receive_batch` | POST | `/api/v1/interfaces/batches/{batch_id}` | administrator | `records`: List, `amount_field`: Text? | Receive an interface batch and check its count and control total |
| `reports.retention` | GET | `/api/v1/reports/retention` | any user |  | List the records that can be disposed of |
| `reports.ybs` | GET | `/api/v1/reports/ybs` | any user |  | Report the young, beginning and small farmer loans |
| `respa.preview_counseling_summary` | GET | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/respa-counseling-summary` | loan_officer, compliance, examiner |  | Read the fictional RESPA counseling summary |
| `respa.record_counseling_provision` | POST | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/respa-counseling-provisions` | loan_officer, compliance | `trigger_event_id`: Int, `recipient_party_id`: Id, `provided_at`: Timestamp, `delivery_method`: Text, `list_document_id`: Id, `delivery_document_id`: Id, `source_kind`: Text, `source_acquired_on`: Date | Record documentary proof of an earlier RESPA counseling list provision |
| `respa.record_counseling_trigger` | POST | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/respa-counseling-triggers` | loan_officer, compliance | `trigger_kind`: Text, `received_at`: Timestamp, `received_by`: Text, `evidence_document_id`: Id, `calendar_document_id`: Id?, `calendar_through`: Date?, `office_open_dates`: List? | Record the application information received for RESPA counseling |
| `respa.record_evidence` | POST | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/respa-evidence` | loan_officer, underwriter, compliance | `kind`: Text, `evidence`: Object, `document_id`: Id, `as_of_date`: Text, `change_reason`: Text? | Record scoped RESPA evidence |
| `respa.record_heloc_anchor` | POST | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/respa-counseling-heloc-anchors` | loan_officer, compliance | `counseling_trigger_event_id`: Int, `channel`: Text, `application_provided_at`: Timestamp?, `application_received_at`: Timestamp?, `election_document_id`: Id, `application_document_id`: Id, `eligibility_document_id`: Id | Record evidence of a proposed HELOC counseling timing anchor |
| `respa_referral.list` | GET | `/api/v1/applications/{application_id}/respa-referrals` | loan_officer, customer_service_rep, underwriter, approver, closer, compliance, examiner |  | Inspect referral evidence |
| `respa_referral.preview` | GET | `/api/v1/applications/{application_id}/respa-referrals/{referral_event_id}/summary` | loan_officer, compliance, examiner |  | Preview a fictional affiliated business disclosure |
| `respa_referral.record` | POST | `/api/v1/applications/{application_id}/respa-referrals` | loan_officer, compliance | `credit_request_id`: Id, `recipient_party_id`: Id, `provider_party_id`: Id, `referral_at`: Timestamp, `source_document_id`: Id, `relationship_evidence`: Text, `required_use`: Bool, `referrer_type`: Text? | Record a settlement provider referral |
| `respa_referral.record_compensation` | POST | `/api/v1/applications/{application_id}/respa-referrals/compensation` | loan_officer, compliance | `referral_event_id`: Int, `credit_request_id`: Id, `provider_party_id`: Id, `amount`: Text, `source_document_id`: Id | Record referral compensation evidence |
| `respa_referral.record_delivery` | POST | `/api/v1/applications/{application_id}/respa-referrals/delivery` | loan_officer, compliance | `referral_event_id`: Int, `document_id`: Id, `delivered_at`: Timestamp, `relationship_disclosed`: Bool, `charge_estimate_disclosed`: Bool, `separate_paper`: Bool, `delivery_evidence_document_id`: Id?, `delivery_method`: Text?, `actual_content`: Text?, `relationship_text`: Text?, `charge_min`: Text?, `charge_max`: Text? | Record a delivered referral disclosure |
| `respa_x.occurrence` | GET | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/respa-x/occurrences/{event_id}` | loan_officer, compliance, examiner |  | Read documentary X evidence status |
| `respa_x.record_occurrence` | POST | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/respa-x/occurrences` | loan_officer, compliance | `rule`: Text, `trigger_kind`: Text, `trigger_at`: Timestamp, `trigger_document_id`: Id, `route_document_id`: Id, `calendar_document_id`: Id, `office_open_dates`: List, `calendar_through`: Date, `recipient_party_id`: Id, `route_basis`: Text?, `purchase_basis`: Text?, `settlement_all_attend`: Bool?, `received_by`: Text?, `collateral_link_id`: Id?, `settlement_transaction`: Text?, `settlement_lender_is_agent`: Bool?, `settlement_meeting_held`: Bool?, `settlement_waiver`: Bool? | Record a documentary X occurrence |
| `respa_x.record_provision` | POST | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/respa-x/provisions` | loan_officer, compliance | `trigger_event_id`: Int, `recipient_party_id`: Id, `provided_at`: Timestamp, `document_id`: Id, `provision_document_id`: Id, `source_kind`: Text, `delivery_method`: Text, `official_source_url`: Text?, `content_version`: Text? | Record evidence of a prior X provision |
| `reviews.committee_decision` | POST | `/api/v1/applications/{application_id}/review/decision` | approver | `upheld`: Bool, `reasons`: List? | Record the committee decision and send the notice of it |
| `reviews.completion_options` | GET | `/api/v1/applications/{application_id}/review/completion-options` | loan_officer, customer_service_rep, compliance, examiner |  | List the notices, evaluator lists and deadlines for review completion |
| `reviews.evaluation_contract_entered` | POST | `/api/v1/applications/{application_id}/review/evaluation/contract-entered` | loan_officer, customer_service_rep, compliance | `deadline_id`: Int, `evaluator`: Text, `entered_on`: Date, `contract_reference`: Text, `lender_standards_attested`: Bool | Record the applicant's written evaluation contract |
| `reviews.evaluator_engaged` | POST | `/api/v1/applications/{application_id}/review/evaluation/engaged` | loan_officer, customer_service_rep, compliance | `evaluator`: Text | Record that the applicant engaged an evaluator from the list |
| `reviews.evaluator_list_received` | POST | `/api/v1/applications/{application_id}/review/evaluation/list-received` | loan_officer, customer_service_rep, compliance | `list_event_id`: Int, `party_id`: Id, `received_on`: Date, `evidence_reference`: Text | Record an applicant's receipt of the evaluator list |
| `reviews.evaluator_list_sent` | POST | `/api/v1/applications/{application_id}/review/evaluation/list-sent` | loan_officer, customer_service_rep, compliance | `evaluators`: List | Record that the list of three evaluators went to the applicant |
| `reviews.reasons_delivered` | POST | `/api/v1/applications/{application_id}/review/reasons-delivered` | loan_officer, customer_service_rep, compliance | `deadline_id`: Int, `delivered_on`: Date, `evidence_reference`: Text | Record delivery of specific reasons for an applicant's request |
| `reviews.reasons_requested` | POST | `/api/v1/applications/{application_id}/review/reasons-requested` | loan_officer, customer_service_rep, compliance | `notice_event_id`: Int, `party_id`: Id, `requested_on`: Date, `evidence_reference`: Text | Record an applicant's request for specific reasons |
| `reviews.record_committee_meeting` | POST | `/api/v1/applications/{application_id}/review/committee/meeting` | approver, compliance | `meeting_date`: Date, `document_id`: Id | Record the actual credit review committee meeting |
| `reviews.request` | POST | `/api/v1/applications/{application_id}/review` | loan_officer, customer_service_rep, compliance | `received_on`: Date, `party_id`: Id? | Handle the written request for credit review of a denial |
| `reviews.request_evaluation` | POST | `/api/v1/applications/{application_id}/review/evaluation` | loan_officer, customer_service_rep, compliance |  | Record that the applicant asked for an independent evaluation |
| `reviews.schedule_committee` | POST | `/api/v1/applications/{application_id}/review/committee` | approver, compliance | `meeting_date`: Date, `applicant_waived_notice`: Bool? | Set the date of the credit review committee |
| `risk_assessments.list` | GET | `/api/v1/credit-requests/{credit_request_id}/risk-assessments` | loan_officer, customer_service_rep, underwriter, approver, closer, compliance, examiner |  | Read scoped borrower and exposure assessments |
| `risk_assessments.record` | POST | `/api/v1/credit-requests/{credit_request_id}/risk-assessments` | underwriter | `rated_party_id`: Id, `pd_grade`: Int, `analysis`: Object, `ucs_class`: Text?, `ucs_basis`: Object?, `facility_lgd_tier`: Text?, `lgd_basis`: Object? | Record scoped borrower and exposure assessment |
| `score_notice_basis.record` | POST | `/api/v1/applications/{application_id}/score-notice-basis` | loan_officer, underwriter, compliance | `credit_request_id`: Id, `party_id`: Id, `evidence`: Object | Record the evidence for one consumer's score notice |
| `spec.decisions` | GET | `/api/v1/institution/decisions` | any user |  | List the institution decisions with their sources (working assumptions) |
| `spec.document` | GET | `/api/v1/spec` | any user |  | Read the specification as Markdown with its list of headings |
| `spec.trace` | GET | `/api/v1/trace` | any user |  | Show the traceability table: each ID with its code and tests |
| `spec.trace_item` | GET | `/api/v1/trace/{spec_id}` | any user |  | Show one specification ID with its text, code and tests |
| `system.about` | GET | `/api/v1/about` | no user needed |  | Institution name and the time of the clock |
| `system.health` | GET | `/api/v1/health` | no user needed |  | Check that the service and its database work |
| `system.operations` | GET | `/api/v1/operations` | no user needed |  | List each operation of the API |
| `system.roles` | GET | `/api/v1/roles` | no user needed |  | List the system roles with their labels |
| `tasks.close` | POST | `/api/v1/tasks/{task_id}/close` | loan_officer, customer_service_rep, underwriter, approver, closer, funding_authorizer, funding_releaser, compliance, administrator |  | Close a task |
| `tasks.list` | GET | `/api/v1/applications/{application_id}/tasks` | any user |  | List the tasks of an application |
| `tasks.request_purpose_review` | POST | `/api/v1/applications/{application_id}/tasks/{task_id}/request-purpose-review` | loan_officer, underwriter, customer_service_rep, approver, closer, compliance |  | Ask a Loan Officer to review a current purpose-analysis task |
| `tasks.request_role` | POST | `/api/v1/applications/{application_id}/tasks/request-role` | loan_officer, underwriter, customer_service_rep, approver, closer, compliance | `gate_id`: Text, `blocker_code`: Text | Ask a role to address an open application stop |
| `trid.post_consummation_correction` | POST | `/api/v1/applications/{application_id}/trid/post-consummation-correction` | loan_officer, compliance | `credit_request_id`: Id, `information_event_id`: Int, `corrected_cd_communication_id`: Id, `correction_evidence_document_id`: Id | Record a corrected disclosure after settlement |
| `trid.post_consummation_info` | POST | `/api/v1/applications/{application_id}/trid/post-consummation-info` | loan_officer, compliance | `credit_request_id`: Id, `consummation_event_id`: Int, `settlement_event_on`: Date, `information_received_at`: Timestamp, `amount_change_evidence_document_id`: Id, `description`: Text, `amount_change`: Text, `consumer_amount_changed`: Bool, `per_diem_interest_only`: Bool | Record information about a settlement change |
| `trid.record_closing_disclosure_evidence` | POST | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/closing-disclosure-evidence` | loan_officer, compliance | `evidence_document_id`: Id, `charges`: List, `general_lender_credits`: Money, `specific_lender_credits`: Money, `settlement`: Object | Record documented Closing Disclosure settlement facts |
| `trid.record_corrected_disclosure` | POST | `/api/v1/applications/{application_id}/trid/corrected-disclosure` | loan_officer, compliance | `credit_request_id`: Id, `recipient_party_id`: Id, `method`: Text, `delivered_at`: Timestamp, `evidence_document_id`: Id, `version_reference`: Text, `change_kind`: Text, `change_value`: Text, `information_event_id`: Int? | Record delivery of an external corrected Closing Disclosure |
| `trid.record_loan_estimate_evidence` | POST | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/loan-estimate-evidence` | loan_officer, compliance | `evidence_document_id`: Id, `cost_offer_expires_at`: Timestamp?, `rate_locked`: Bool?, `rate_lock_expires_at`: Timestamp?, `transaction`: Object?, `contract`: Object?, `contact`: Object?, `purchase`: Object?, `refinance`: Object?, `fee_details`: List?, `escrow_analysis`: Object?, `escrow_required`: Bool? | Record documented supplemental Loan Estimate facts |
| `trid.record_tolerance_evidence` | POST | `/api/v1/applications/{application_id}/trid/tolerance-evidence` | loan_officer, compliance | `credit_request_id`: Id, `evidence_document_id`: Id, `charges`: List, `estimated_specific_credits`: Decimal, `estimated_general_credits`: Decimal, `actual_specific_credits`: Decimal, `actual_general_credits`: Decimal, `prior_refund`: Decimal, `prior_refund_document_id`: Id?, `prior_refund_occurred_at`: Timestamp?, `prior_refund_reflected_in_final`: Bool?, `settlement_final`: Bool | Record settlement evidence for tolerance review |
| `trid.record_tolerance_revision` | POST | `/api/v1/applications/{application_id}/trid/tolerance-revision` | loan_officer, compliance | `credit_request_id`: Id, `communication_id`: Id, `evidence_document_id`: Id, `reason`: Text, `information_received_at`: Timestamp, `circumstance_kind`: Text, `change_description`: Text, `affected_charges`: Object, `reason_details`: Object? | Record the evidence for an affected charge revision |
| `trid.send_closing_disclosure` | POST | `/api/v1/applications/{application_id}/credit-requests/{credit_request_id}/closing-disclosure/send` | closer | `method`: Code | Send a Closing Disclosure for one credit request |
| `trid.tolerance_cure` | POST | `/api/v1/applications/{application_id}/trid/tolerance-cure` | loan_officer, compliance | `credit_request_id`: Id, `consummation_event_id`: Int, `excess_evidence_document_id`: Id, `refund_amount`: Money, `refund_occurred_at`: Timestamp, `refund_evidence_document_id`: Id, `corrected_cd_communication_id`: Id | Record a tolerance refund and corrected disclosure |
| `trid.tolerance_preview` | GET | `/api/v1/applications/{application_id}/trid/tolerance/{credit_request_id}` | loan_officer, customer_service_rep, compliance, closer, examiner |  | Review a request's estimated tolerance refund |
| `underwriting.add_exception` | POST | `/api/v1/applications/{application_id}/underwriting/exceptions` | underwriter, approver | `standard`: Text, `compensating_factors`: Text | Record an exception to a standard that is not met |
| `underwriting.get` | GET | `/api/v1/applications/{application_id}/underwriting` | underwriter, approver, examiner |  | The standard results and the exceptions on file |
| `underwriting.preview_atr` | GET | `/api/v1/credit-requests/{credit_request_id}/atr` | underwriter, approver, examiner |  | Read ability-to-repay factors and portfolio QM status |
| `underwriting.preview_dti` | GET | `/api/v1/credit-requests/{credit_request_id}/dti` | underwriter, approver, examiner |  | Read the current ATR debt-to-income calculation and its evidence |
| `underwriting.record_atr` | POST | `/api/v1/credit-requests/{credit_request_id}/atr` | underwriter | `evidence`: Object | Record the Credit Analyst’s ability-to-repay conclusion |
| `underwriting.record_atr_scope` | POST | `/api/v1/credit-requests/{credit_request_id}/atr-scope` | underwriter | `exclusion`: Text, `document_id`: Id, `rationale`: Text | Record documentary ability-to-repay scope |
| `underwriting.record_dti` | POST | `/api/v1/credit-requests/{credit_request_id}/dti` | underwriter, approver | `evidence`: Object | Record ATR debt-to-income evidence and calculate its result |
| `underwriting.record_narrative` | POST | `/api/v1/applications/{application_id}/underwriting/narrative` | underwriter | `credit_narrative`: Text | Write or change the credit narrative before the decision |
| `underwriting.record_standards` | POST | `/api/v1/applications/{application_id}/underwriting/standards` | underwriter, approver | `standards`: List | Record the result of each underwriting standard |
| `underwriting.scorecard` | GET | `/api/v1/credit-requests/{credit_request_id}/scorecard` | loan_officer, underwriter, approver, compliance, examiner |  | The recommendation of the scorecard for a credit request |
| `users.get` | GET | `/api/v1/users/{user_id}` | no user needed |  | Get one demonstration user |
| `users.list` | GET | `/api/v1/users` | no user needed |  | List the demonstration users with their roles |
| `valuations.complete` | POST | `/api/v1/valuations/{valuation_id}/complete` | appraiser, loan_officer, customer_service_rep | `facts`: Object, `document_id`: Id? | Store the result of a valuation |
| `valuations.desk_item` | GET | `/api/v1/valuations/{valuation_id}/desk` | appraiser |  | Show one valuation order of the user, with the collateral |
| `valuations.evaluators` | GET | `/api/v1/collateral/{collateral_id}/evaluators` | any user |  | List the parties that can be the evaluator of one collateral |
| `valuations.list` | GET | `/api/v1/collateral/{collateral_id}/valuation-list` | any user |  | List the valuations of one collateral |
| `valuations.mine` | GET | `/api/v1/valuations/mine` | appraiser |  | List the valuations that are ordered from the evaluator party of the user |
| `valuations.order` | POST | `/api/v1/collateral/{collateral_id}/valuations` | loan_officer, customer_service_rep | `evaluator_party_id`: Id | Order a valuation of a collateral |
| `valuations.record_completion` | POST | `/api/v1/applications/{application_id}/deadlines/{deadline_id}/valuation-completion` | loan_officer, customer_service_rep, compliance | `copy_event_ids`: List, `electronic_consent_evidence`: Text? | Record the copies that completed a valuation duty |
| `valuations.record_copy` | POST | `/api/v1/applications/{application_id}/valuation-copies` | loan_officer, customer_service_rep, compliance | `valuation_id`: Id, `version_event_id`: Int, `recipient_party_id`: Id, `method`: Code, `delivered_at`: Timestamp, `received_at`: Timestamp?, `receipt_evidence`: Text?, `prior_version_event_id`: Int?, `revision_description`: Text?, `no_value_calculation_method_impact`: Bool? | Record delivery evidence for a valuation version |
| `valuations.record_hpml_prior_sale_review` | POST | `/api/v1/credit-requests/{credit_request_id}/hpml-prior-sale-review` | underwriter, compliance | `evidence`: Object | Record the written HPML prior sale review |
| `valuations.record_waiver` | POST | `/api/v1/applications/{application_id}/valuation-waivers` | loan_officer, customer_service_rep, compliance | `applicant_party_id`: Id, `waived_at`: Timestamp, `form`: Code, `evidence`: Text, `affirmative`: Bool, `version_event_id`: Int? | Record an applicant appraisal copy timing waiver |
| `valuations.rely_on` | POST | `/api/v1/valuations/{valuation_id}/rely-on` | underwriter, approver |  | Mark the valuation that the decision relies on |
| `valuations.revise` | POST | `/api/v1/valuations/{valuation_id}/revisions` | appraiser | `facts`: Object, `predecessor_event_id`: Int, `document_id`: Id, `reason`: Text | Record a sourced successor to a completed valuation |
| `valuations.select_hpml_limit` | POST | `/api/v1/credit-requests/{credit_request_id}/hpml-limit` | underwriter, compliance | `collateral_id`: Id | Select the verified FHFA county limit |
| `why.attribute` | GET | `/api/v1/why/{entity}/{attribute}` | any user |  | Say why a field exists |
| `worklists.mine` | GET | `/api/v1/worklists/mine` | any user |  | Show the work lists of the roles of the acting user |
<!-- operations:end -->

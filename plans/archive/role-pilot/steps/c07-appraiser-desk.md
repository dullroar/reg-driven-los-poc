---
id: c07-appraiser-desk
status: done
depends_on: [t04-screens-applications, c05-work-lists]
touches:
  - src/los/services/valuation.py
  - src/los/operations/valuations.py
  - src/los/operations/extra_d03.py
  - src/los/web/routes/applications.py
  - src/los/web/templates/applications/valuations.html
  - src/los/web/routes/appraiser.py
  - src/los/web/templates/appraiser
  - tests/api/test_valuations.py
  - tests/api/test_appraiser.py
  - tests/services/test_valuation.py
  - tests/web/test_appraiser.py
  - tests/web/test_text_appraiser.py
  - tests/web/test_applications.py
  - docs/spec/issues/c07-appraiser-desk.md
  - data/reference/system_tables.d/c07-appraiser-desk.csv
  - tests/api/operation_roles.d/c07-appraiser-desk.csv
  - src/los/operations/registry.py
  - test-cases/flows.py
  - tests/api/test_headless_scenario.py
  - tests/api/test_operation_roles.py
  - tests/api/test_extra_d03.py
  - tests/web/test_text_applications.py
  - src/los/api/openapi.py
lane: app-screens
gate: python3 scripts/dev.py test tests/api tests/services tests/web && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py && python3 test-cases/run.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-08T03:27:33Z"
evidence: gate passed 2026-12-08 (driver-verified)
---
# Give the appraiser a desk: the ordered valuations and the result form, with the independence checks

## The findings (F-09 medium, F-10 low)

Read `plans/archive/role-pilot/reference/findings.md`, rows F-09 and F-10. The list "Evaluator" offers each party in the database, also the applicant of another application. The card of a valuation never shows "Relied on". The appraiser has no screen.

## Read first

- `plans/archive/role-pilot/reference/decisions.md`, D-1 (the appraiser) and `plans/archive/role-pilot/reference/role-matrix.md`.
- Specification Part I, requirement 053; section 3.5 (`VALUATION`: `credential`, `independence_attestation`, `no_target_value_certification`); AR-13; IC-2.
- `src/los/services/valuation.py`, `src/los/operations/valuations.py`, `src/los/operations/extra_d03.py`.
- `src/los/web/routes/applications.py` (the valuation routes) and `src/los/web/templates/applications/valuations.html`.

## Change

- Write the tests first.
- **Order.** The list of evaluators holds only a party with the party role `evaluator`. The service refuses an evaluator that is a party of the application in another role (applicant, borrower, guarantor, seller, collateral owner).
- **Desk.** Add the page `/appraiser` (role `appraiser`): the valuations that are ordered from the evaluator party of the user and are not complete, then the complete ones. Add the operation that it needs, for example `valuations.mine`.
- **Result form.** A page for one valuation of the desk. It shows the collateral, the property address and the order. It does not show the amount of the credit request, the pricing or the decision. It asks for the value, the value basis, the date, the approaches used, the credential, the inspection, and two confirmations: the independence attestation and the certification that no target value was given.
- **Completion.** The service refuses to complete a valuation of the kind `appraisal` or `valuation` when one of the two confirmations is not `true`, or the credential is absent. It names the citation in the error.
- **Card.** On the valuation page of the application, show the name of the evaluator, "Relied on" for the valuation with `relied_on_for_decision`, and the value only when the valuation is complete. Show "Order", "Record the result" and "Rely on this valuation" only to a role that may do the act.
- Write the issue file: the specification has no user role for the appraiser and no rule on what the appraiser may see. Say what you built.

## Do not change

- AR-13 and gate G-03. Files outside `touches`. The `gate` command.

## Done when

- A test proves that the appraiser completes an appraisal on the desk and cannot read the credit request.
- A test proves that an applicant of the same application is refused as the evaluator.
- The gate passes.

## Record

2026-12-07, after the orchestrator decision. The gate passed. Each part ran as its own command:

| Command | Result |
| --- | --- |
| `python3 scripts/dev.py test tests/api tests/services tests/web` | 1061 passed |
| `python3 scripts/check_issues.py` | 85 issue files, 0 problems |
| `python3 scripts/check_api_parity.py` | 0 problems |
| `python3 test-cases/run.py` | 23 of 23 cases passed |
| `python3 scripts/dev.py check` | exit code 0, 2741 passed |

This attempt changed the callers of the completion and of the order, and the example of `valuations.complete`. No expected result in `test-cases/` changed.

Decisions that later steps need:

- New operations: `valuations.mine`, `valuations.desk_item` (role `appraiser`) and `valuations.evaluators`. New pages: `/appraiser` and `/appraiser/{valuation_id}`.
- The list "Evaluator" holds only a party with the party role `evaluator` on an application. The demonstration data has none. Thus a walk (`g03`, `j01`, `j02`, `j04`) first adds the appraisal firm to an application with the role Evaluator.
- The screens say "Record the value", not "Record the result": the glossary does not permit "result" on a screen.
- The completion of an `appraisal` or a `valuation` needs the two confirmations and the credential in the same call.
- A person must verify the citation 12 CFR 614.4255 (see the issue file).
- `valuations.order` accepts a party ID that no party has. Two tests in `tests/api/test_operation_roles.py` use this (`another-evaluator`). This step did not add a check.

## Resume notes

Orchestrator, 2026-12-07: `src/los/operations/registry.py` refuses each `GET` of a user who is only an appraiser, except the names in `APPRAISER_READS` and the groups in `APPRAISER_GROUPS`. Step `c05-work-lists` added `worklists.mine` there. If this step adds an operation that the appraiser reads (for example `valuations.mine`), add its name to `APPRAISER_READS`. The file is in `touches` for this reason only.

Worker, 2026-12-07: **blocked on `touches`**. The code of the step is complete and its own tests pass. The gate fails. The two new refusals of the step are correct, but files outside `touches` do the acts that the service must now refuse. This step did not change them.

Last checks, 2026-12-07:

- `python3 scripts/dev.py test tests/api tests/services tests/web`: 944 passed, 34 failed. Each failure is in a group below.
- `python3 test-cases/run.py`: 13 of 23 cases passed. The failures that show an error stop at `complete the appraisal` in `test-cases/flows.py`. HP-05 finds no loan, because HP-01 stops.
- `python3 scripts/check_issues.py`, `python3 scripts/check_api_parity.py`, `python3 scripts/check_context.py`: passed.
- `python3 scripts/dev.py check` (all tests): not run to the end, because the tests above fail.

Decision necessary (orchestrator): add these files to `touches`. `test-cases/flows.py` changes the input of a system test case only, not an expected result.

| File | Change |
| --- | --- |
| `test-cases/flows.py` (about line 210) | Add `"independence_attestation": "true"` and `"no_target_value_certification": "true"` to the facts of `complete the appraisal`. |
| `tests/api/test_headless_scenario.py` (about line 341) | Add the same two facts to the completion. |
| `tests/api/test_operation_roles.py` (lines 261 to 289) | `order(api, "s01-party-1")` uses the applicant as the evaluator. Use a party ID with no part in the application, for example `"another-evaluator"`, in `other` and in `test_a_valuation_with_no_kind_is_not_open_to_data_entry`. Add `credential` and the two confirmations to `facts` in `test_only_the_appraiser_of_the_order_completes_an_appraisal`. |
| `tests/api/test_extra_d03.py` (line 13) | Order from `inst-party-appraiser`, not from `s01-party-1`. |
| `tests/web/test_text_applications.py` (line 62) | Order from `inst-party-appraiser`, not from `s01-party-1`. |

The failures in `test_compliance_file.py` (API and web), `test_text_compliance_file.py` and `book_a_home_loan` come from `test_headless_scenario.py`. Not verified: that no other failure hides behind these.

Optional: `src/los/api/openapi.py` (about line 243) has the example of `valuations.complete`. Add the two confirmations and the credential to the example if it is for an appraisal.

Do not remove the branch of this step before the next attempt: it holds the work.

Decisions that later steps need:

- New operations: `valuations.mine`, `valuations.desk_item` (role `appraiser`) and `valuations.evaluators`. New pages: `/appraiser` and `/appraiser/{valuation_id}`.
- The list "Evaluator" holds only a party with the party role `evaluator` on an application. The demonstration data has none. Thus a walk (`g03`, `j01`, `j02`, `j04`) first adds the appraisal firm to an application with the role Evaluator.
- The screens say "Record the value", not "Record the result": the glossary does not permit "result" on a screen.
- The completion needs the confirmations and the credential in the same call. A stored value does not count.
- Verify the citation 12 CFR 614.4255 (see the issue file).

### Orchestrator decision, 2026-12-07 (after attempt 1)

Attempt 2 was stopped by the orchestrator before it did work. The six files of the table above are in `touches` now. Make the changes of the table, as the worker wrote them. The independence checks stay as they are: the callers give the inputs that a real completion needs. In `test-cases/flows.py`, change only the input of `complete the appraisal`, not an expected result. Make the example of `valuations.complete` in `src/los/api/openapi.py` complete. Then run the gate, with `python3 test-cases/run.py` at 23 of 23.

Worker, 2026-12-07 (after the decision): the blocker is resolved. Nothing remains. See "Record".

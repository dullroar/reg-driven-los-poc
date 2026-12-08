---
id: c07-appraiser-desk
status: pending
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
claimed_by: ""
claimed_at: ""
evidence: ""
---
# Give the appraiser a desk: the ordered valuations and the result form, with the independence checks

## The findings (F-09 medium, F-10 low)

Read `plans/role-pilot/reference/findings.md`, rows F-09 and F-10. The list "Evaluator" offers each party in the database, also the applicant of another application. The card of a valuation never shows "Relied on". The appraiser has no screen.

## Read first

- `plans/role-pilot/reference/decisions.md`, D-1 (the appraiser) and `plans/role-pilot/reference/role-matrix.md`.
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

(none yet)

## Resume notes

Orchestrator, 2026-12-07: `src/los/operations/registry.py` refuses each `GET` of a user who is only an appraiser, except the names in `APPRAISER_READS` and the groups in `APPRAISER_GROUPS`. Step `c05-work-lists` added `worklists.mine` there. If this step adds an operation that the appraiser reads (for example `valuations.mine`), add its name to `APPRAISER_READS`. The file is in `touches` for this reason only.

# Changelog of the specification

Newest first. Each line names the issue files (in `issues/`) that caused the change.

## Revision 1 (2026-12-04)

No ID was added, removed or renumbered.

Section 0.3 and section 3 (data):

- New types `Int`, `Bool`, `Year`, `Decimal`, `Record`. A list is a `Record`. `Ref`, `Document` and `Communication` mean `Id`. (a01-catalog-table-cell-types)
- Each cell of 3.5 and 3.7 has its own type. (a01-catalog-table-cell-types)
- ID attributes are keys, not facts. (a01-catalog-policy-and-identity)
- The record `policy` of 3.12 is the entity `INSURANCE_POLICY` with its own attributes. (a01-catalog-policy-and-identity, c13-closing-closing-facts)
- 3.13 has tables for `LOAN` and `DISBURSEMENT` with type, class and requirement. It names the requirements that a report computes. (a01-catalog-loan-requirements, c13-closing-closing-facts)
- 3.13 gives the content shape of the origination snapshot. (c14-reports-snapshot-shape)
- New 3.14 lists the 46 attributes that the rules and gates read. (a09-rules-base-rule-attributes, c06-deadlines-conditions-readings)
- 3.11: new attribute `reasons_reviewed_by`; the rating scale is set by the institution; a committee decision is an event, not a `credit_decision`. (c12-gates-decision-reasons-reviewed-by, c08-decision-risk-rating-scale, c17-services-review-committee-decision-record)
- 3.7: table of the derivation of `finance_charge` and `origination_charge_for_eir`. (c16-services-intake-finance-charge-simplified)

Section 1 and section 4:

- New institution parameter `institution_address`. (c09-notices-core-creditor-address-and-receipt-event, c17-services-review-deadline-events)
- Working values for the four periods that the regulations leave open. (a03-institution-institution-choices)
- Section 4 has code sets for every `Code` attribute that had none, and `party.farming_posture`. (a01-catalog-code-values-missing, a09-rules-base-rule-attributes)

Sections 5 to 9:

- AR-06: the rule for a mixed application. (b06-ar06-reg-b-notice-regime-mixed-application)
- AR-18: the institution uses the score disclosure exception when the facts prove it. (b18-ar18-risk-based-pricing-score-exception)
- 6.2: event types without an EV ID, with their payload keys; EV-11 can occur twice (send and receipt). (c05-deadlines-notice-clocks-event-names-and-readings, c09-notices-core-creditor-address-and-receipt-event, c17-services-review-deadline-events)
- 7.1: the observed holiday in BD-G and BD-P. (a08-calendars-observed-holiday-definition)
- 7.2: readings of the engine for DL-04, DL-14, DL-14a, DL-15, DL-19, DL-27, DL-32, DL-33 and for a rule with no determination. (c04-deadlines-engine-receipt-and-missing-determination, c05-deadlines-notice-clocks-event-names-and-readings, c06-deadlines-conditions-readings, c17-services-review-deadline-events)
- 8: readings for N-01, N-04, N-06, N-07, N-08, N-09 and the meaning of "consumer" in N-R3. (c09-notices-core-creditor-address-and-receipt-event, c10-notices-rest-n04-n06-readings, c10-notices-rest-n07-model-clause-compare, c10-notices-rest-n08-content-deferred, c17-services-review-committee-decision-record)
- 9: readings for the retention periods. (c15-retention-periods)

API and screen steps:

- AR-14: `gross_cash_farm_income` is derived from the income lines; an override needs a second approver. (h09-headless-scenario-derived-income-and-conditions)
- 7.2: the act that meets a condition is the plain event, recorded through `deadlines.record_condition`. (h09-headless-scenario-derived-income-and-conditions)
- 3.11: the caller gives the standard results; exceptions and compensating controls are recorded as acts. (h05-api-decision-missing-service-functions, h05a-decision-services-no-standards-code)
- Deferred, no change: the notice address and demonstration data (h09-headless-scenario-notice-of-action-address), the catalog entity rows and test count (h05a-decision-services-entities-not-in-touches, h05a-decision-services-catalog-test-counts-entities).

Part III:

- Working answers for OI-01 to OI-08, OI-09 to OI-11, OI-12, OI-13 and OI-14, each marked "adopted for the proof of concept; counsel to confirm". No question is closed. (a03-institution-legal-interpretation, a03-institution-institution-facts, a03-institution-institution-choices)
- A note on the two known limits: the HMDA code mapping and the APR for irregular periods. (c14-reports-hmda-codes, c01-calc-apr-scope)

Issues that this revision defers, and the follow-up issues, are in the `## Resolution` section of each issue file. The follow-up issues are `c20-spec-revision-1-*.md`.

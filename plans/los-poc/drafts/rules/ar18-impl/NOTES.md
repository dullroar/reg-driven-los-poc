No extension CSV files: every fact the rule reads is already in the catalog (`materially_less_favorable_terms` is in attributes.d/a09-rules-base.csv). The rule reads no parameter.

I could not write the issue files, because the allowed paths do not include docs/spec/issues. Please write these issues:

1. b18-ar18-risk-based-pricing-score-exception (kind: unclear).
   - The specification marks the 12 CFR 1022.74(d) credit score disclosure exception [U].
   - The step file says to use the exception whenever it is available.
   - The rule does this. It gives the exception only when the facts prove it:
     - `collateral_type` is in {dwelling_1_4, farm_real_estate, manufactured_home, multifamily};
     - `residential_units` is 1 to 4;
     - `attached_to_real_property` is Y.
   - `Unknown` gives indeterminate. N gives no exception.
   - The exception is checked before the terms test, so `materially_less_favorable_terms` is not read in that case.

2. "1 to 4 units" is a constant (MIN_UNITS, MAX_UNITS), not a parameter. It is part of the regulatory definition, not an adjustable threshold. A parameter would also make every test context supply it. AR-02 should agree.

Read order and assumptions:
- `used_in_pricing` is read without a default. An absent value gives indeterminate, the more restrictive reading. It is not an exemption flag.
- Only borrower roles count (applicant, co_applicant, borrower, co_borrower), the same as in AR-03.
- When there is only one `pricing_terms` row, `rate_set_date` is not read.
- When there are several rows, the one with the latest `rate_set_date` decides. On a tie, the later ID in the child order decides.
- No `pricing_terms` row raises MissingFact `credit_request:<id>:child:pricing_terms`.
- An AR-01 outcome other than consumer, agricultural or business_commercial gives indeterminate, with missing_facts `determination:AR-01:<id>`, as in AR-03.

Reason values in details:
- `reason` is empty for notice_required, score_disclosure_exception and the AR-01 indeterminate case.
- `credit_report_ids` is [] in the business case and in the no-report case.
- An indeterminate result that comes from MissingFact (through `evaluate`) has empty details.

Gap for the specification: the rule does not test whether the borrower is a natural person. 12 CFR 1022.72 is about consumers. A consumer purpose under AR-01 normally implies a natural person.

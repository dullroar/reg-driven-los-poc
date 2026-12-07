No extension CSV files: every fact and parameter that the rule reads is already in attributes.csv, attributes.d/a09-rules-base.csv or parameters/base.csv.

Assumptions and points for issues (docs/spec/issues/b08-ar08-hmda-*.md):

1. Cites: the step file lists 1003.3(c)(2), (3), (7), (9), (10). The fiduciary exclusion is 1003.3(c)(1), so I added "12 CFR 1003.3(c)(1)". This is [U]: written from memory of the Regulation C numbering. The one CITES tuple is used for every outcome.

2. Order and indeterminate: the rule reads credit_form first, because credit_form selects the reporter parameter. A reporter parameter that is not Y or N gives indeterminate with missing_facts "parameter:<name>:value". An undecided AR-02 (indeterminate outcome, or no Bool dwelling_reg_c in details) or an indeterminate AR-01 does not stop the check at once. The later exclusions can still give excluded. Only when no exclusion applies is the result indeterminate, with missing_facts "determination:AR-02:<collateral_id>" or "determination:AR-01:<cr_id>", in the same form as AR-03.

3. Loan amount: the first of note_amount, commitment_amount, approved_amount, requested_amount. When none exists, MissingFact names "credit_request:<id>:requested_amount".

4. HMDA purpose: the rule sums the amounts for each use_of_proceeds code and takes the code with the largest total. On a tie, a home-related purpose wins (more restrictive: the loan stays reportable). With no purpose_allocation rows, the rule raises MissingFact "credit_request:<id>:purpose_allocation" and does not default to "other". The purpose is computed only for a business_commercial loan or a reportable loan. Other outcomes give "". refinance_debt maps to "refinancing" without a check that the debt paid off was secured by a dwelling. Regulation C needs that check. purpose_allocation.payoff_of_existing_debt holds the data and could be used later.

5. hmda_business_purpose_flag is False for institution_not_a_reporter and for the indeterminate reporter case, because AR-01 is not read there. In every other result it is true when AR-01 is business_commercial.

6. The volume thresholds (1003.3(c)(11) and (12)) and the institution test (1003.2(g)) are carried only by the hmda_reporter_* parameters (OI-01). The rule does not read hmda_closed_end_threshold or hmda_open_end_threshold.

7. Purchase-related exclusions: they never apply to an origination. A comment in the code says so.

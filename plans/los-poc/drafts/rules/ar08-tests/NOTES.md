Assumptions the rule module must match for these tests to pass:

1. AR-02 result shape. The tests give AR-02 for each collateral as `Result("flags_set", details={...})` with the four flags. The rule should read only `details["dwelling_reg_c"]`. It should treat an outcome of `indeterminate`, or an absent result, as not decided.

2. Undecided collateral. If no linked collateral has `dwelling_reg_c` true and at least one AR-02 result is undecided, the outcome is `indeterminate` (DT-1, the more restrictive reading). With no links at all, or with every link false, the outcome is `excluded` / `not_dwelling_secured`.

3. Undecided AR-01. When AR-01 is `indeterminate` on a dwelling-secured loan that passes the exclusions before it (temporary financing, minimum amount), the outcome is `indeterminate`. When an earlier exclusion already applies, AR-01 is not needed and the outcome is `excluded`. This follows the order of exclusions in the step file.

4. Reporter check first. `credit_form` is read first, because it selects the reporter parameter. A missing `credit_form` therefore gives `missing_facts == ("credit_request:CR1:credit_form",)`. The value `Unknown` of the reporter parameter gives `indeterminate`.

5. Empty exclusion reason. For `reportable`, `exclusion_reason` is empty. The tests accept `""` or `None`. For `institution_not_a_reporter`, the tests read `collect_demographics` with `.get(..., False)`, so an early return with fewer keys still passes. Note that the step file asks for all four keys on each result.

6. Loan amount. The context gives only `requested_amount`, so any reading of the chain (note, commitment, approved, requested) finds it. The minimum test is strict: 499.99 is excluded, and 500.00 and 500.01 are reportable ("under $500 excluded", 12 CFR 1003.3(c)(7)).

7. Consumer loans and `other`. A consumer loan with HMDA purpose `other` (family_living) is reportable. The business-purpose exclusion applies only when AR-01 is `business_commercial`. This matches the spec and the step file. Reg C reports consumer dwelling-secured loans of any purpose.

8. Volume thresholds. The spec's "below-threshold volume for that credit form" is treated as part of the institution reporter parameters (OI-01). It is not a separate transaction test, so no test reads `hmda_closed_end_threshold` or `hmda_open_end_threshold`. If the module reads them, it needs no new test, but the engineer should confirm.

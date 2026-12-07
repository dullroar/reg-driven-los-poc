Assumptions in these tests. The module must agree with them:

1. Borrower parties are the application_party rows with a role in applicant, co_applicant, borrower and co_borrower (architecture section 9). A guarantor's report does not count. The step file says "each borrower party", and test_a_report_of_a_guarantor_does_not_count depends on it.

2. Navigation follows architecture section 9:
   - credit_request -> parent application -> application_party children -> parent party -> credit_report children.
   - collateral_link children of the credit request -> parent collateral.
   - pricing_terms children of the credit request.

3. Every collateral in the tests carries all three facts (collateral_type, residential_units, attached_to_real_property). The tests therefore do not depend on the order of reads.
   - Residential real property with 1 to 4 units is checked with dwelling_1_4 (1 and 4 units) and multifamily (5 units).
   - A manufactured home with attached_to_real_property N is not real property, so it gets no exception.

4. Read order follows the step file: AR-01, then reports, then collateral, then terms. Two tests use this:
   - With no report used in pricing, the terms fact is absent. The result is still not_applicable.
   - For the exception case, the terms fact is absent. The result is still score_disclosure_exception.

5. Every pricing_terms row has rate_set_date, because the module must compare dates to pick the latest row. A test puts the newer row first in the child list. This checks that the module picks by date and not by list position. A credit request with no pricing_terms row at all is not tested, because the step file is silent on it.

6. For notice_required and score_disclosure_exception, `reason` is "empty". The tests assert only that it is falsy ("" or absent or None).
   - For indeterminate results, the tests do not check `details`.
   - For the agricultural case, the tests do not check credit_report_ids.

7. The tests do not cover the specification point that the risk-based pricing notice is not given before the approval decision is communicated. That is DL-30, a deadline, not this rule.

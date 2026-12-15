# s03: agricultural real estate loan on a farm with a farmhouse

A farmer asks for 250000.00 to buy an 80 acre farm. The farm includes a farmhouse in which the farmer lives.
The institution takes a first lien. The transaction value is 250000.00.

Acceptance tests: AT-07 and AT-14.

- AR-02 gives `dwelling`: the farmhouse is a dwelling for Regulation B.
- AR-07 gives `applies`. A first lien on a dwelling secures the loan, so the appraisal copy rule applies and
  notice N-03 is due on the third business day. Monitoring information is not requested: the loan is not
  primarily to buy or refinance the dwelling as a principal residence.
- AR-13 gives `valuation`: the value is not over 250000.00.

## How AR-13 follows the transaction value (AT-14)

The primary repayment source of this loan is the income of the farm. It is not the sale or the rent of real
estate. The seed records the farming-individual basis and its supporting reference, a business-loan exemption
claim on the collateral link, and both sale and rental dependencies as negative. These facts support the
business-loan exemption of 12 CFR 614.4260(c) for a transaction value of 1000000.00 or less.

| Transaction value | Repayment source as in the seed | Repayment source depends on the rent of real estate |
| --- | --- | --- |
| 250000.00 | `valuation` | `valuation` |
| 250000.01 | `valuation` (exemption) | `appraisal_licensed_or_certified` |
| 1000000.01 | `appraisal_certified` | `appraisal_certified` |

The acceptance test of AT-14 sets `depends_on_real_estate_rental` of the repayment source to `Y`. Then it changes
the transaction value and runs the rules again. The system test case EC-05 proves both readings.

A demonstration should change `transaction_value` and show how AR-13 follows. To show the result at 250000.01
with no exemption, first set `depends_on_real_estate_rental` to `Y`. This change needs a reason.

The fictional planned closing date is 2027-03-15; it is not an actual consummation.

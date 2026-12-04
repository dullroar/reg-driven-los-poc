# s03: agricultural real estate loan on a farm with a farmhouse

A farmer asks for 250000.00 to buy an 80 acre farm. The farm includes a farmhouse in which the farmer lives.
The institution takes a first lien. The transaction value is 250000.00.

Acceptance tests: AT-07 and AT-14.

- AR-02 gives `dwelling`: the farmhouse is a dwelling for Regulation B.
- AR-07 gives `applies`. A first lien on a dwelling secures the loan, so the appraisal copy rule applies and
  notice N-03 is due on the third business day. Monitoring information is not requested: the loan is not
  primarily to buy or refinance the dwelling as a principal residence.
- AR-13 gives `valuation`: the value is not over 250000.00. At 250000.01 the outcome changes to
  `appraisal_licensed_or_certified`. At 1000000.01 it changes to `appraisal_certified`. The acceptance test
  changes the transaction value and runs the rules again.

A demonstration should change `transaction_value` and show how AR-13 follows.

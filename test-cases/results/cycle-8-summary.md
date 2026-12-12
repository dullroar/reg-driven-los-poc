# System test cycle 8: TRID and ability to repay

On 2026-12-12, the [cycle 8 run](./cycle-8-run.md) passed 61 of 61 cases with 2,935 HTTP API calls. The five new cases passed alone and in the full run. All data and evidence are fictional.

| Case | Result |
| --- | --- |
| CT-01 | A $100 required credit-report fee increased to $250. Consummation locked a $150 tolerance cure. A recorded refund and an externally delivered corrected disclosure met the request's DL-07a duty. |
| CT-02 | A $5,000 advance with 23 payments of $230 and a final payment of $280 produced an APR of 10.50 percent to two decimal places. |
| CT-03 | A corrected Closing Disclosure documented a new prepayment penalty. Receipt on March 2 started DL-06 with a March 5 due date. |
| CT-04 | Documented income and debt produced a 35.00 percent debt-to-income ratio. The result remained available on the same request. |
| CT-05 | A balloon loan failed the portfolio QM product test. The analyst separately recorded a supported conclusion that the borrower could repay. |

No check failed in this run. The test uses the HTTP API and does not read the database or import product code. The corrected disclosure and refund evidence attest fictional acts. The test does not send money or deliver a document outside the product. The Closing Disclosure case tests the added-penalty path to a new wait; it does not test every APR correction path. The disclosures contain modeled content, not the layout of the official forms. The run is automated evidence, not a test by staff or a legal review.

The [checkpoint record](../../plans/archive/demo-correctness/steps/t14-checkpoint.md) gives the strict trace results and the result of the full gate.

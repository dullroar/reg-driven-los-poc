# s08: construction loan for a commercial facility (HVCRE)

A company asks for a construction loan of 2000000.00 for a cold storage facility. The as-completed value is
4000000.00. The company contributed 500000.00, which is 12.5 percent of the value. The loan is made in 2026
(expected closing date 2026-12-15). Rent of the finished facility repays the loan.

Acceptance test: AT-18.

- AR-19 gives `hvcre`, with a risk weight of 150 percent. The contributed capital is under 15 percent.
- With a contribution of 600000.00 before the first advance, an LTV in the limit and a retention clause in the
  contract, AR-19 gives `not_hvcre` with the exclusion `contributed_capital`. The acceptance test changes the
  facts and runs the rules again.
- For a loan of 450000.00, AR-19 gives `not_hvcre` with the exclusion `small_loan`.

A demonstration should change `borrower_contributed_capital` and show how AR-19 follows.

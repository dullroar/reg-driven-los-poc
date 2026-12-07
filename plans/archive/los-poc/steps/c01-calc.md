---
id: c01-calc
status: done
depends_on: [a06-loader, a07-params]
touches:
  - src/los/calc/*
  - src/los/db/schema/35_apor.sql
  - tests/calc/*
  - docs/spec/issues/c01-calc-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require 050 051 052 093
claimed_by: claude sonnet
claimed_at: "2026-12-04T17:49:43Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Write the calculations: APR, effective interest rate, APOR lookup, rate spread, LTV

Pure calculation functions. The rules read their results as derived facts (`apr`, `apor`, `rate_spread`, `eir`). A later service step stores the results; this step only computes.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 3.7, rule AR-09, test AT-08.
- `plans/los-poc/architecture.md`: sections 5 and 14.

## Change

- `src/los/calc/cashflow.py`: `payment_schedule(principal, annual_rate_pct, term_months, amortization_months=None, payments_per_year=12) -> list[Decimal]` (level payments, a balloon when the amortization is longer than the term), and `internal_rate(advances, payments, periods_per_year) -> Decimal`: the periodic rate that makes the present value of the payments equal to the advances, by bisection, as an annual percent rounded to 3 places. Use `Decimal` only.
- `src/los/calc/apr.py`: `apr(amount_financed, payments, payments_per_year=12)`: the annual percentage rate for regular unit periods (Regulation Z Appendix J, actuarial method: periodic rate times periods per year). `amount_financed(principal, prepaid_finance_charges)`. Mark with `@implements("050")`. Say in the docstring what this function does not cover (odd first periods, multiple advances) and write an issue that names the limit.
- `src/los/calc/eir.py`: `effective_interest_rate(principal, payments, stock_amount, origination_charges, stock_retired_at_end=True, payments_per_year=12)`: discounted cash flow under 12 CFR 617.7125: the borrower receives the principal less the stock purchased and the origination charges, pays the payments, and gets the stock back at the end when `stock_retired_at_end` is true. `allocate(total, weights)` to share stock and charges among loans that close together (parameter `eir_allocation_method`: `pro_rata_by_principal`). Mark with `@implements("093")`.
- `src/los/calc/apor.py` and `src/los/db/schema/35_apor.sql`: a table `apor` loaded from `data/reference/apor.csv` through the `reference_loader` hook of `los.db.loader`; `lookup_apor(conn, rate_type, term_years, rate_set_date) -> (apor, table_date) | None`: the row of the newest table date on or before the rate-set date, for the rate type and the term. `rate_spread(apr, apor) -> Decimal` with 3 places. Mark with `@implements("051", "052")`.
- `src/los/calc/ltv.py`: `ltv(loan_amount, prior_lien_balances, value) -> Decimal` (4 places) and `combined_ltv`.
- Tests with `pytest.mark.spec("050", "051", "052", "093")`: a 30-year fixed loan of 100000.00 at 6.000 with no charges has an APR of 6.000; with 2000.00 of prepaid finance charges the APR is higher (assert the value to 3 places, and prove it by discounting the payments at that rate); an EIR with no stock and no charges equals the note rate; stock of 1000.00 returned at the end raises the EIR; the AT-08 lookup (APOR 6.550 for a fixed 30-year rate set on 2027-03-01) and the spread 1.500 for an APR of 8.050; a lookup before the first table date gives `None`.

## Do not change

- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- a06-loader: the `reference_loader` hook.
- a03-institution: `data/reference/apor.csv`.

## Done when

- No `float` in the package (search for `float(`).
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes).

## Resume notes

(none)

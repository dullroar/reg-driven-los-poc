- The seed load does not run the rules, and `seeded_rt` is built with `runtime_for` (no start-up hooks, so no
  fact listener). The test therefore calls `los.rules.engine.run_rules` for `s05-app` as the When ("AR-15 runs
  for A"). This is the same engine call that each intake service makes at its end.
- The key names of `AR-15` `details` are not in the code that I was given, except `borrower_total` (read by
  `los.workflow.decision._exposure`). I did not assert a key for the attributed party. The proof of attribution
  is the outcome `over_limit` (A alone is 23000000.00 with the commitment, under the 30000000.00 limit) and the
  value of `borrower_total`.
- The specification does not say if `borrower_total` holds the new commitment. The test accepts 27500000.00 or
  30500000.00 and refuses the totals of A alone. If the step file of AR-15 fixes the meaning, narrow the
  assertion to one value.
- The test relies on `lending_limit_base` = 200000000.00 and `lending_limit_pct` = 15 in
  `data/reference/parameters/base.csv`, as the s05 README says.
- No second case is given in the Then of AT-13, so there is one test function. I did not add a contrast case
  with `control_condition_met = N`: with no interdependence facts on file, AR-15 can give `indeterminate`, and
  the specification gives no expected value for that case.

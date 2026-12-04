1. Parameter units. The step file gives the test values "percent 0.15" and "hold limit 0.10". The binding catalog (`parameters/base.csv`) stores these values in percent: `lending_limit_pct` = 15, `internal_hold_limit_pct` = 10, and the attribution parameters = 50, 25, 50. The relationship facts are ratios (0.30). The tests use the catalog units. This means the rule must divide each percent parameter by 100 before it multiplies by the base or compares it with a ratio. A rule that follows the step file literally (base * 0.15 and ratio >= 50) gives wrong results with the real catalog. The same mismatch affects the attribution thresholds, so the step file needs a correction.

2. The tests compare amounts in details as Decimal, not as text. The number of places (30000000.00 or 30000000.0000) is therefore free.

3. Assumptions that the tests make about the reads:
   - The rule finds relationships with `ctx.children("party", A, "party_relationship")` and finds the sides with the parents `from_party` and `to_party`.
   - For `owns`, a missing `voting_pct` does not give indeterminate (step test 3).
   - For `controls_votes`, `ownership_pct` is not read without a default.
   - `control_condition_met` is read without a default, and only when the voting share is at or over the threshold.
   - The loan amount uses the chain of architecture section 9 (note_amount first, requested_amount last).
   - `by_party` holds the borrowers.

4. The module is imported explicitly (`import los.rules.ar15_lending_limit`) as well as `los.rules`. This makes sure the rule is registered even if the package `__init__` does not import its rule modules.

5. The step file asks for issues on two points. The tests attribute a guaranteed party in full, and they treat `existing_exposure` as already net of the 614.4358(b) exclusions. The module step must write those issues.

No extension CSV is needed. Every name that the rule reads is in a catalog file: existing_exposure and control_condition_met are in attributes.d/a09-rules-base.csv. The relationship attributes are in attributes.csv. All the parameters are in parameters/base.csv.

1. Unit of the percent parameters (contradiction). parameters/base.csv stores lending_limit_pct=15, internal_hold_limit_pct=10 and the attribution parameters 50/25/50, with the unit "percent". The step file and its tests use fractions: "percent 0.15", "limit of 0.10", ownership 0.50 against the threshold. The facts ownership_pct, voting_pct and receipts_share_pct are Ratio (0.30).
   - The rule normalizes each share parameter in `_fraction`: a value over 1 is divided by 100. So the catalog values and the test values give the same result.
   - Proposal: fix one convention for "_pct" parameters (percent or fraction) in the architecture, then remove the normalization.

2. Rounding. The limit and the hold limit are quantized to cents with ROUND_DOWN, because the smaller limit is the safer one. AT-12 gives limit "30000000.00", borrower_total "30500000.00", available "-500000.00".

3. Issue to write: b15-ar15-lending-limit-liability-extent (kind: gap). This step builds two assumptions:
   - A guaranteed party is attributed in full. The specification says the attribution is "to the extent of liability, unless taken in abundance of caution", and no fact holds the extent.
   - existing_exposure is taken as already net of the 12 CFR 614.4358(b) exclusions.

4. Issue to write: b15-ar15-lending-limit-attribution-scope (kind: unclear). Four points:
   (a) supplies_receipts_to is tested in one direction only (A supplies receipts to B), as the step file and spec 1.2 say. My recollection is that 614.4359(a)(2) states interdependence symmetrically ("one borrower's receipts derived from the other"). This was not checked against the text.
   (b) Attribution is one level deep: a party related to an attributed party is not chained.
   (c) effective_from and effective_to of a relationship are not read, so an ended relationship still attributes. This is the more restrictive reading.
   (d) An `owns` row with neither ownership_pct nor voting_pct gives indeterminate. An `owns` row with only one share present is tested on that share alone.

5. How missing facts are handled:
   - An application with no borrower row gives indeterminate, with missing_facts "application:<id>:borrower".
   - A credit request with none of note_amount, commitment_amount, approved_amount or requested_amount gives indeterminate, with "credit_request:<id>:requested_amount".
   - existing_exposure is read with default 0.00, as the step file says. So it can not be the test of a missing fact. Use the missing requested_amount, or an absent or Unknown control_condition_met, for that test.

6. Test writers: control_condition_met is read with no default. "Without the control condition" must be the fact "N". An absent fact gives indeterminate.

7. The new commitment is the sum of all credit requests of the application. It is added to the total of each borrower.

# Review findings: rules-consumer

The batch stopped at its output limit. This record is from a direct review of Part II and the code.

### R1 Mixed purpose can resolve without a named analysis

- Kind: code
- Specification: AR-01, Part II §5. “Where allocation is mixed, a named person records the primary-purpose conclusion and reasons.” Section 3.14 names the three fields.
- Code: `src/los/rules/ar01_primary_purpose.py:41–64`, `primary_purpose`. The old code tested the conclusion alone, then used `amount * 2 > total` when no conclusion applied.
- Problem: A mixed request could determine downstream exemptions without evidence of who made the analysis or why.
- Test: A 60/40 agricultural and consumer split with no analysis, no reasons, or no analyst must be `indeterminate`.
- Confidence: high

### R2 Consumer credit does not always get regime A

- Kind: code
- Specification: AR-06, Part II §5. “If any credit request has AR-01 outcome `consumer`, the outcome is regime A and no revenue test runs.”
- Code: `src/los/rules/ar06_reg_b_notice_regime.py:78–101`, `reg_b_notice_regime`. The old code returned early when `undecided` was not empty.
- Problem: A second request with no determination hid a known consumer request.
- Test: One consumer and one undecided request must give `regime_a` in either order, without testing revenue.
- Confidence: high

### R3 Missing revenue hides a borrower who qualifies for regime B

- Kind: code
- Specification: AR-06, Part II §5. “Regime C needs revenue over the breakpoint for each borrower party; one party at or below it gives regime B.”
- Code: `src/los/rules/ar06_reg_b_notice_regime.py:116–143`, `reg_b_notice_regime`. The old `ctx.fact` calls required every borrower's revenue before the threshold test.
- Problem: A missing revenue stopped the rule even when another borrower's revenue established the more protective regime.
- Test: Two business borrowers with $500,000 for one and no revenue on file for the other must give `regime_b` in either order.
- Confidence: high

### R4 An empty borrower test can produce Regulation Z coverage

- Kind: code
- Specification: AR-03, Part II §5, distinguishes borrowers who are not natural persons. Section 3.9 says `indeterminate` applies “when a needed fact is missing.”
- Code: `src/los/rules/ar03_reg_z_coverage.py:34–61`, `reg_z_coverage`. The old `if borrower_kinds and all(...)` check allowed an empty list to reach `COVERED`.
- Problem: The rationale asserted that a borrower was a natural person when there was no borrower.
- Test: A consumer request with only a guarantor must be `indeterminate` and identify the missing borrower link.
- Confidence: high

### R5 Seller and lender charges can raise the EIR

- Kind: code
- Specification: Part II §3.7, fee flags. “Paid by the seller or by the lender” is not applicable to `origination_charge_for_eir`.
- Code: `src/los/services/pricing.py:101–114`, `derive_fee_flags`. The old payer test set `finance = False` but left the origination flag true when the payee was a creditor.
- Problem: The calculation included charges that the borrower did not pay.
- Test: A $500 creditor fee paid by the seller or lender must leave the EIR unchanged.
- Confidence: high

### R6 Spread rounding can turn a loan into an HPML

- Kind: code
- Specification: Part II §0.3 defines rates as “stored unrounded.” Section 3.7 defines the spread as `apr - apor`. AR-05 compares that spread to the threshold.
- Code: `src/los/calc/apor.py:42–44`, `rate_spread`. The old code called `quantize(Decimal("0.001"), ROUND_HALF_UP)`.
- Problem: A spread below an inclusive threshold could round up to it.
- Test: APR 8.050 less APOR 6.5504 must return 1.4996, below 1.500.
- Confidence: high

### R7 APOR can use a term that is farther from the loan term

- Kind: code
- Specification: Part II §3.7 calls for a “comparable transaction.” Step `c16-services-intake` selects the nearest available term.
- Code: `src/los/services/pricing.py:247–273`, `_derive_apor` and `_closest_term`. The old code rounded the loan term with `(term_months + 6) // 12` before measuring distance.
- Problem: Rounding the loan term first could create a tie where none existed.
- Test: With 20-year and 30-year rates, a 294-month loan must use 20 years.
- Confidence: high

### R8 Cost allocation can assign a negative charge

- Kind: code
- Specification: AR-09, Part II §5, requires allocation “by a documented method.” OI-06 uses the principal as the weight.
- Code: `src/los/calc/eir.py:36–53`, `allocate`. The old code rounded all shares up at a half cent and assigned the entire remainder to one loan.
- Problem: The correction could make a loan's share negative when the total was positive.
- Test: Split $0.02 among four equal weights. Assign two one-cent shares and two zero shares.
- Confidence: high

### R9 The data model does not identify costs shared at closing

- Kind: specification
- Specification: AR-09, Part II §5. “When several loans close together, stock and charges are allocated among them by a documented method.”
- Code: `src/los/services/pricing.py:276–299`, `_derive_eir`, reads the stock and fee rows on `credit_request_id`. `src/los/rules/ar09_fca_eir_disclosure.py:58–63`, `fca_eir_disclosure`, uses requests on the same application to select the allocation method.
- Problem: Neither the data model nor the pricing service can identify a closing group or a shared cost.
- Test: Two loans close together and share one cost. A third request on the application closes separately and must get none of that cost.
- Confidence: high

### R10 Report use is not scoped to the decision or the price

- Kind: specification
- Specification: AR-17 and AR-18, Part II §5. The notice depends on the actual use of a report and, for AR-17, must “disclose the credit score used.”
- Code: `src/los/rules/ar17_fcra_adverse_action.py:45–49`, `fcra_adverse_action`, reads `used_in_decision` and all child score IDs. `src/los/rules/ar18_risk_based_pricing.py`, `_reports_used_in_pricing`, reads `used_in_pricing` without a request or terms reference on the fact.
- Problem: A report can affect one request but not another. A report can have two scores but only one may affect the decision. Section 3.6 has no facts to express either distinction.
- Test: Use one of two report scores for a decision and use the report in pricing only the first of two requests. Only that score and request should trigger the respective content.
- Confidence: high

### R11 The closing gate does not list DL-30

- Kind: specification
- Specification: DL-30, Part II §7.2. “Before consummation, and not before the approval decision is communicated.” The G-05 row in §7.3 does not include DL-30.
- Code: `src/los/workflow/gates/g05_g07.py:32–44`, `CONDITION_RULES`, stops at DL-29. `src/los/deadlines/conditions.py`, `condition_state`, counts any matching stop event.
- Problem: The specification does not tie this duty to the gate or name a prerequisite event for approval communication.
- Test: A required disclosure recorded before communication must not meet DL-30. A required but unmet DL-30 must stop consummation.
- Confidence: high

## Other checks

- Compared the dwelling definitions, TRID collateral conditions, HPML exemptions and resale thresholds, Reg B monitoring conditions, and HMDA exclusions against their rule branches and tests.
- Checked the dated APOR lookup and its event, the HPML disclosure and escrow conditions, and the risk-based pricing condition. The DL-30 gap is in R11.
- Checked AR-17 notice data and the notice gate for credit report content. The missing scope of report use is in R10.
- Checked `RuleContext` handling of `Unknown`, derived pricing writes, versioned fact writes and the traceability markers for the changed functions.
- Checked the institution parameters used for thresholds, the `facts.record` refusal of derived attributes, and the restricted monitoring store path. The API parity check found no screen outside the operation layer.

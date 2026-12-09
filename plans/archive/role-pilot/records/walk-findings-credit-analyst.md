# Findings of the walk `credit-analyst`

User: Ulysses Underhill (`u-uw1`), role Credit Analyst, on a new demonstration database.
An address with `{id}` stands for the ID of the application that the line names.
Step `k01-walk-findings` repairs the product and removes the lines "Known problem:" from the job aid.

## 1. No screen records the results of the underwriting standards

- Did: opened the decision screen of an application in underwriting, for example A-2027-0016.
- Expected: a form that records each standard: measured value, threshold and "Met".
- The product: shows "No standard is recorded." and no form. The operation `underwriting.record_standards` exists and has no screen. The form "Add an exception" shows only for a standard that is not met. Thus a person cannot add an exception on a screen.
- Address: `/applications/{id}/decision`
- Job aid: task "Analyse a credit request that is not scored".

## 2. The choice of a valuation counts as the order of the valuation

- Did: on A-2027-0016, clicked "Rely on this valuation", then recorded the decision "Approve". The demonstration data already holds the same choice by the same user.
- Expected: the decision is recorded. The Loan Officer ordered the valuation. CD-2 names the user who "ordered the valuation", and the role matrix gives the choice of the value to the Credit Analyst.
- The product: refuses: "The user 'Ulysses Underhill' did both duties of the pair 'order valuation vs decide'." The check in `src/los/workflow/decision.py` (`_application_users`) counts each user who entered any fact of a valuation.
- Address: `/applications/{id}/decision`
- Job aid: task "Record a decision".
- Note: if the more restrictive reading is intended, the screen and the role matrix must say it.

## 3. No scored credit request of the demonstration can be decided

- Did: on A-2027-0022, entered a risk rating and clicked "Decide as the scorecard recommends".
- Expected: a scored decision, as task 3 of the job aid needs.
- The product: the check G-03 refuses, because the dwelling has no valuation. The portfolio (`04-scored-approve`) orders no valuation. The Credit Analyst cannot order one. With finding 2, the analyst who chooses the value then cannot decide.
- Address: `/applications/{id}/decision`
- Job aid: task "Read a scored credit request".

## 4. A risk rating of grade 6 or more shows "Not recorded"

- Did: on A-2027-0025, recorded "Deny" with the risk rating 7 and the reason "Repayment capacity".
- Expected: the part "Recorded decision" shows "Grade 7".
- The product: shows "Risk rating: Not recorded". The code set `credit_decision.risk_rating` holds the grades 1 to 5 only, while the delegations use grades up to 13. The walk uses grade 5.
- Address: `/applications/{id}/decision`
- Job aid: task "Deny a credit request with specific reasons".

## 5. Screens that break the standard for text

These do not stop a task. The job aid has no "Known problem:" line for them.

| Text on the screen | Problem | Address |
| --- | --- | --- |
| "The reasons were confirmed against the file." | The glossary does not permit "file" for an application. | `/applications/{id}/decision` |
| "The valuation '(a record)' needs an interior inspection (AR-05, AR-13)." (A-2027-0019) | The valuation has no name. | `/applications/{id}/decision` |
| "The rule cannot decide: credit report:(a record):used in decision is not known." (A-2027-0022, AR-17) | Internal form, not a sentence. | `/applications/{id}` |
| "YBS [V for the small test and entity look-through; U for exact age and experienc (AR-14)" | The name of the rule is cut and holds working marks. | `/applications/{id}/determinations` |
| The messages for two duties, for no delegated authority and for missing terms | No name of a rule and no citation (screen standard, part 4). The duty pair shows as "order valuation vs decide". | `/applications/{id}/decision` |
| "Rely on this valuation" for a valuation that the decision relies on | The screen offers an act that is already done. | `/applications/{id}/collateral/{id}/valuations` |

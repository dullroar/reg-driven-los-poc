# Walk findings: one list

Step `k01-walk-findings` keeps this list. The detail of each finding is in `walk-findings-<role>.md`.
Equal findings are together. Role codes: LO (Loan Officer), CSR, CA (Credit Analyst), CS (Compliance Specialist),
EX (Examiner), OR (Other Roles), AP (Appraiser), OD (owner decision of 2026-12-07).

Severity: **high** stops a task or shows data that it must not show. **medium** makes a task hard.
**low** is text or order only.

State: **repaired** = the product or the data is repaired and the walk passes.
**repaired, no test** = also, no automated test of its own proves the repair.
**issue** = an issue file in `docs/spec/issues/` holds the question. **open** = not done.

| Finding | Where found | Severity | State |
| --- | --- | --- | --- |
| A due notice of a denied or withdrawn application is on no work list | OD | high | repaired |
| A receipt of today is later than the clock, so the fee gate stays closed | LO F1 | high | repaired |
| The record of a party shows the full tax ID | CSR 7 | high | repaired |
| No link to the compliance file | CS 1, EX F1 | high | repaired |
| No link to the lineage page | CS 1, EX F2 | medium | repaired, no test |
| The Examiner has no link to the reports | EX F3 | medium | repaired |
| The Compliance Specialist has no link to the parameters | CS 10 | low | repaired, no test |
| No link to the record of the application (notice recipient) | CSR 2 | medium | repaired |
| Loan Officer and representative cannot reach the answer of the applicant | OR F-1 | high | repaired, no test |
| The Examiner cannot read the decision | EX F6, F10 | medium | repaired by the link to the compliance file |
| No list of sent notices | CSR 4, EX F4 | high | repaired |
| The recipient list offers the appraisal company | LO F6, CSR 5, CS 6 | medium | repaired, no test |
| The order of parties and of work list rows changes | CSR 10, CS 6 | low | repaired, no test |
| The application page does not show the missing items | CSR 3 | medium | repaired |
| The collateral address refuses a normal address | LO F2 | high | repaired |
| No screen records a condition before closing | LO F3, OR F-2 | high | repaired |
| No screen records a document or asks for a verification | CSR 1 | high | repaired |
| No screen records the underwriting standards | CA 1 | high | repaired |
| Empty places on the appraiser order page | AP F1 | medium | repaired |
| The completed order does not show all of the credential | AP F3 | medium | repaired |
| Empty places for an ordered valuation | LO F6 | low | repaired, no test |
| A risk rating of grade 6 or more shows "Not recorded" | CA 4, OR F-3 | high | repaired |
| The retention report cannot be made | CS 2 | high | repaired; issue `k01-walk-findings-fca-retention` |
| The dashboard shows no counts | CS 7 | low | repaired |
| "Rule: Not found" in a reason | CS 8 | medium | repaired, no test of the reason itself |
| The screen has no download of the HMDA register | CS 4 | medium | the product had it (step `e05`); job aid only |
| The quarter cannot be locked; the gate names no application | CS 5 | high | repaired |
| The page "why" has no link and no citation | LO F5 | medium | repaired |
| The monitoring form has no ethnicity or race, and accepts no answer | CS 6 | medium | repaired (aggregate categories only) |
| The demonstration has no scored request that can be decided | CA 3 | high | repaired (data) |
| The farm property of the open order has no address | AP F2 | medium | repaired (data) |
| The daily job counts internal warnings as missed deadlines | OR F-5 | low | repaired |
| Links between job aids | OR N-1 | low | repaired |
| An empty application can be marked complete | LO F4 | medium | issue `k01-walk-findings-complete-application` |
| No act to refuse an override | CS 3 | medium | issue `k01-walk-findings-override-refusal` |
| The choice of a valuation counts as the order of the valuation | CA 2 | high | issue `k01-walk-findings-valuation-order-duty` |
| No screen shows the text of the regulation | EX F7 | medium | issue `k01-walk-findings-regulation-text` |
| The demonstration cannot go from approval to booking or to funding | OR F-2 | high | repaired (the walk completes `A-2027-0015`; no change of data) |
| No link to the record of the lien and no form for an insurance policy, so the release gate stays closed | OR F-2 | high | repaired |
| The override reports do not name the application | CS 11 | low | open |
| A denied application shows open closing notices | EX F5 | medium | open (check the rule) |
| A legal deadline is "Met" after its date (DL-14) | EX F8 | medium | open (check the rule) |
| A task can name a fact that is not the missing one | CSR 8 | low | open |
| Error and screen texts break the standard (codes, quotation marks, cut names, working marks) | LO F6, CSR 6, CSR 9, CA 5, CS 9, EX F9, OR F-4, F-6, AP F4 | low | open |

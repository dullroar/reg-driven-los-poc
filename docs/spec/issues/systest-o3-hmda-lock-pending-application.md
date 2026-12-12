---
id: systest-o3-hmda-lock-pending-application
spec_ids: [G-08, AR-08, DL-31, "080"]
kind: unclear
status: applied
---
## What the specification says

G-08 says that every final action in the quarter has a complete, validated register row or a documented exclusion. AR-08 decides if a credit request is reportable.

## The problem

In system test case HP-05, the lock of the 2027Q1 register is refused with `AR-08_MISSING` for the seed credit request `s09-cr-1`. The register row of the HP-01 loan is valid.

The summary of test cycle 1 calls the seed application `s09-app-1` pending, in the state `inquiry`, with no final action. The seed data does not agree in full. The file `data/seed/s09-hmda-home/application.csv` gives this application the facts `action_taken` = `denied` and `action_taken_date` = 2027-02-10. G-08 reads only these two facts to find a final action. It does not read the workflow state.

Thus there are two questions:

- Is a final action that is on file, but that the workflow did not make, a final action for G-08? WF-2 says that only the workflow sets the action taken. The seed data does not follow that path.
- Must a final action with no AR-08 determination block the lock? The specification does not say it in these words.

## What this step did (the working assumption, the more restrictive reading)

The code is not changed. G-08 takes each application with the facts of a final action in the quarter. A credit request of that application with no AR-08 determination blocks the lock, because it can be reportable. An application with no final action fact is not in the list.

## Proposed change to the specification

State in G-08 that a final action with an AR-08 result that is absent or `indeterminate` blocks the lock. State which record makes an action final. The owner can also decide to correct the seed data: give `s09-app-1` a workflow state that agrees with its final action, or run its determinations when the data loads.

## Resolution

Applied in revision 4 under owner decision D-4. The specification records the policy and the distinct source predicates. Implementation and tests follow in the named product step. See `plans/archive/demo-correctness/records/a01-source-audit.md` for qualifications and counsel questions.

## Product correction

Regulation C requires recording within 30 calendar days after the quarter of final action. The action and date depend on the actual disposition. For example, commentary permits the date of receipt of an express withdrawal or the date on its written notification. This product reads the recorded action date for the quarter. It does not compute that date from the current workflow status. The workflow check and lock refusal are product policy D-4, not a federal software lock requirement. [12 CFR 1003.4 and official interpretations](https://www.consumerfinance.gov/rules-policy/regulations/1003/4/)

The lock distinguishes an action and workflow disagreement from a missing AR-08 decision. For an inconsistent record, identify the application and the disagreement before asking for a determination. For a consistent final action with no determination, identify the application and credit request, and direct the user to run the application's determinations. A pending application without a final action does not enter the quarter. A final action without a known date or other evidence needed to place it correctly requires review. No quarter is guessed.

The original HP-05 accepted a refusal and then skipped the rebuild check. The revised case first expects `AR-08_MISSING` for the seeded denied application, with the instruction to run determinations. It then records a simulated monitoring response after AR-08 finds the request reportable. The rebuilt quarter must contain both valid reportable rows, not the agricultural loan. The lock must succeed and the next rebuild must fail. This verifies actual lock behavior. It does not verify annual filing readiness.

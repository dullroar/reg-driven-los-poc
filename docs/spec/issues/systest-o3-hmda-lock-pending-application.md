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

Applied in revision 4 under owner decision D-4. The specification records the policy and the distinct source predicates. Implementation and tests follow in the named product step. See `plans/demo-correctness/records/a01-source-audit.md` for qualifications and counsel questions.

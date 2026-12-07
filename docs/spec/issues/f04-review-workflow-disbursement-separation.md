---
id: f04-review-workflow-disbursement-separation
spec_ids: [G-06, IC-2, "203"]
kind: contradiction
status: applied
---
## Resolution

Applied (revision 2) as proposed. Section 10, IC-2: a compensating control never lets one user authorize and release the same disbursement. Section 7.3 repeats it for G-06.


## What the specification says

Section 3.13 and G-06 require the authorizer and releaser to be different users. The IC-2 test allows a compensating control for incompatible duties.

## The problem

The general control can allow a disbursement record that violates the specific rule for its users.

## What this step did (the working assumption, the more restrictive reading)

G-06 always requires two different users for authorization and release. The payee-change duty still follows the general IC-2 rule. A regression test checks the refusal even when a compensating control is on file.

## Proposed change to the specification

State in IC-2 that a compensating control cannot let one user both authorize and release the same disbursement.

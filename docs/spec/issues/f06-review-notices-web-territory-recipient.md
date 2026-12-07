---
id: f06-review-notices-web-territory-recipient
spec_ids: [N-11, AR-12]
kind: gap
status: applied
---
## Resolution

Applied (revision 2). Section 4: new party role `territory_notice_institution`, with who identifies and who verifies the list (staff identify, a compliance user verifies).


## What the specification says

N-11 goes to the other FCS institutions that offer similar credit in the affected territories. Each communication identifies its recipient party.

## The problem

The party roles in section 4 do not identify those institutions. The designated borrower is the recipient of borrower notices.

## What this step did

Staff identify each receiving institution on the application. Use the role `territory_notice_institution` and the party kind `legal_entity`. N-11 goes to all institutions with this role. If none are identified, the send stops. Staff must identify the complete set.

## Proposed change

Add this role to section 4. Specify who verifies the list of affected institutions before delivery.

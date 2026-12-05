---
id: f07-review-api-act-roles
spec_ids: [IC-2, F-3, G-05, DL-34]
kind: gap
status: applied
---
## Resolution

Applied (revision 2). New table 7.4 lists the acts, the roles, the evidence and the independent approval for the demonstration. Delegation limits stay with IC-1. The institution must confirm the interim roles.


## What the specification says

Section 7.2 requires the role of the act and evidence of the act. Section 3.9 requires authority for an override. IC-2 requires an independent person for incompatible duties.

## The problem

The specification does not map all acts to roles. A job title alone does not establish delegated authority. The API step tables allow any user for some acts that refer to a role. The open issue `f03-review-deadlines-condition-roles` lists the condition events.

## What this step did

For the demonstration, the loan officer records a plain condition with a note or a document. An approver or compliance user can approve a rule override requested by another person. The API has no determination for the fee flags. Staff cannot key these derived flags.

## Proposed change to the specification

Publish a table of acts, allowed roles, evidence, delegation limits and independent approvals. Include booking, committee decisions, notice delivery and compensating controls. Assign roles to individual condition events. Confirm the interim roles with the institution.

---
id: c01-roles
spec_ids: ["IC-1", "IC-2", "MI-2"]
kind: gap
status: applied
---
## What the specification says

Section 7.4 gives the roles of some acts. It names staff roles for those acts only. IC-1 and IC-2 apply to each act. MI-2 limits the monitoring information to compliance reporting roles.

## The problem

The specification does not name a role for data entry by a customer service representative, for the appraiser, or for a person who audits. It gives no read-only access for an audit. Thus it does not say that a person who audits must not change data. A party role such as `evaluator` exists only on an application. The specification has no list of the evaluators of the institution, and no link from a user to a party.

## What this step did (the working assumption, the more restrictive reading)

Step `c01-roles` added the roles `customer_service_rep`, `appraiser` and `examiner` (institution decision P-13). A user whose roles are all read-only is refused on each operation that changes data. A user with no role is refused too. No operation allows a read-only role. The role `examiner` gets no read access to the values of the monitoring information.

A user can have a link to one party. The user of the appraiser links to an evaluator party of the institution data. That party has no party role, because the institution data has no application.

## Proposed change to the specification

Add to section 7.4: "An institution can give read-only access for an audit or an examination. A user with only read-only access changes no data. Read-only access gives no read access to the monitoring information (MI-2)."

Add: "A job role is not delegated authority. The institution maps each job role to the acts that it may do. The user of an appraiser is linked to the evaluator party that the user works for."

## Resolution

Applied in revision 3, as a working answer of the institution (P-13). Section 7.4, the table and "Read access".

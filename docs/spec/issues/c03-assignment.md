---
id: c03-assignment
spec_ids: ["028", "F-1", "F-2", "IC-1"]
kind: gap
status: applied
---
## What the specification says

Requirement 028 is "Originating institution, branch, loan officer and approval authority", throughout origination. Section 3 gives no attribute for the loan officer or for the branch of an application.

## The problem

With no attribute, an application has no loan officer. A user cannot see their own work. The specification does not say who sets the officer, who may change the officer, or which role the officer must have.

## What this step did (the working assumption, the more restrictive reading)

- Two attributes of `application`, class E, for requirement 028: `assigned_officer_user_id` and `assigned_csr_user_id`. The customer service representative is not in requirement 028. It is a decision of the institution.
- A loan officer who takes an application is its officer. A representative who is not a loan officer is its representative. A user with the two roles is only the officer.
- The operation `applications.assign` sets the users. Its roles are `loan_officer`, `customer_service_rep` and `compliance`. The officer must have the role `loan_officer`. The representative must have the role `customer_service_rep`.
- A change of a user needs a reason (F-2). The first value needs no reason, as for each fact.
- `facts.record` cannot set or change the two attributes. Thus it does not go around the role check.
- An assignment gives no approval authority. It changes nothing in IC-1.
- The originating institution and the branch are not built. Requirement 028 stays in `docs/spec/deferred.csv` for these parts.

## Proposed change to the specification

Add `assigned_officer_user_id` to the application data of section 3, class E, requirement 028. Say that only a user with the role of a loan officer can be the officer, and that each change keeps its reason. Keep the branch and the organization model as an open part of requirement 028.

## Resolution

Applied in revision 3. Section 3.3 has the two attributes. The branch stays open. Section 7.4 gives the roles of the assignment.

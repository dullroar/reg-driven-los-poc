---
id: d01-bureau
spec_ids: ["020", "168", "169", "171", "172", "AR-17", "AR-18"]
kind: gap
status: applied
---
## What the specification says

Section 3.6 gives the data of `CREDIT_REPORT`: the agency, the time, the permissible purpose, the scores, the address discrepancy notice, the alerts and the two use flags. Requirements 020 and 171 to 172 ask for the source of the credit information, the agency and the score data.

## The problem

The specification names no interface to a consumer reporting agency. It does not say how a report comes into the product, who may get one, or what the product checks before it gets one.

## What this step did (the working assumption, the more restrictive reading)

The product has a simulator of a fictional credit bureau (decision P-14). No call leaves the computer.

- The simulator gives a score from the tax ID of the party. It is not a measure of credit risk.
- It gives key factors from a fixed table by score band.
- Only the loan officer and the customer service representative get a report. The user gives the permissible purpose.
- It refuses a party that is not on the application, a legal entity and a party with no tax ID.
- It records `used_in_decision` and `used_in_pricing` as `Unknown`.
- It records no `address_discrepancy_notice` and no `alerts`. Their absence does not mean that there is no discrepancy or alert.
- It records no event, because no event type for a credit report exists.

A real interface must add at least these items:

- The consent or the written instruction of the consumer, with its evidence, where the purpose needs it.
- A check of the permissible purpose against the application and the role of the party.
- The address discrepancy notice of the agency and the steps to resolve it (requirement 168).
- Fraud alerts and active-duty alerts, and the check of identity that they demand (requirement 169).
- The identity of the consumer that the agency matched, the handling of "no file" and "frozen file", and the retention of the report.
- Protection of the tax ID in transit and at rest.

## Proposed change to the specification

Add an interface to a consumer reporting agency to section 3.6. Say who may request a report, which checks come before the request, and which results the product must record. Add an event type for the receipt of a credit report.

## Resolution

Applied in revision 3. Section 3.6, "Request for a credit report". Section 6.2 names `credit_report_received`. The demo now records that event with the same transaction as the report and score. It keeps the report ID, party ID, source, pull time, and authenticated recording user, on the application that made the request. A later evaluation or use of the party's report in another application does not record a new receipt on that application. The event does not duplicate the score or tax identifier. No real bureau connection is added.

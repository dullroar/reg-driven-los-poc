---
id: c15-retention-periods
spec_ids: ["082", "RR-1", "RR-2", "OI-14", "9"]
kind: unclear
status: applied
---
## What the specification says

Section 9 gives 25 months (consumer) and 12 months (business) as minimum periods. The institution answer OI-14 adds "a system default of 7 years" for application and decision records. Section 9 gives "life of loan plus institution policy [P]" for appraisal records.

## The problem

1. It is not clear whether the 7-year default replaces the minimum periods.
2. OI-14 says "life of loan plus 3 years" for appraisal records. The table leaves the period to policy. The parameter `retention_policy_years_after_payoff` has the value 7.
3. The loan classes (`flood_form`, `flood_notice_receipt`, `appraisal_exemption`, `origination_snapshot`) do not apply when no consummation event (EV-16) exists. The specification is silent on such a record.
4. The `document` entity has no application attribute.

## What this step did

1. The minimum periods of the table. The 7-year default is not applied.
2. The parameter (7 years), which is the longer period.
3. The record keeps its ECOA class only.
4. The code finds the application of a document from the `evidence_document_ids` of the first event that cites it. A document that no event cites has no application and is kept (no disposal date).

## Proposed change

State the four readings in section 9.

## Resolution

Applied. Section 9 has a list of the four readings after RR-2. Part III (OI-14) holds the institution answer and says that counsel sets the final periods and must say if the 7-year default replaces the minimum.

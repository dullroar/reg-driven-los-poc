# c15-retention: retention periods that the table and the institution answer disagree on

## Question 1: default period for application records

Section 9 of the specification gives 25 months (consumer) and 12 months (business) as minimum periods.
Institution answer OI-14 adds "a system default of 7 years" for application and decision records.

Reading that was built: the minimum periods of the table. The step tests name them. The 7-year default is not
applied. Counsel must say if the default replaces the minimum.

## Question 2: appraisal records

OI-14 says "life of loan plus 3 years" for appraisal records. The table of section 9 says "life of loan plus
institution policy [P]". The parameter `retention_policy_years_after_payoff` has the value 7.

Reading that was built: the parameter (7 years), which is the longer period.

## Question 3: records of an application that never became a loan

The loan classes (`flood_form`, `flood_notice_receipt`, `appraisal_exemption`, `origination_snapshot`) do not apply
when no consummation event (EV-16) exists. The record then keeps its ECOA class only. The specification is silent.

## Question 4: the document-to-application link

The `document` entity has no application attribute. The code finds the application of a document from the
`evidence_document_ids` of the first event that cites it. A document that no event cites has no application and is
kept (no disposal date).

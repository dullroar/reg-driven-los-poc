---
id: c14-reports-hmda-codes
spec_ids: ["080", "105", "120", "G-08", "OI-09"]
kind: gap
status: deferred
---
## What the specification says

The numeric codes of the Filing Instructions Guide (FIG) are marked **[U]**. The specification does not give the mapping, and no lawyer or compliance officer has confirmed one.

## The problem

The register row (`src/los/reports/hmda.py`, `build_row`) keeps the internal codes. The action taken also has its external code from the code set `ActionTaken`. These fields still need the official mapping before a real filing: `loan_purpose`, `occupancy`, `lien_status`, `business_purpose_flag`, `action_taken_external`, every monitoring field (the FIG uses numeric codes and the categories of Regulation C Appendix B), and the fields that the step does not build (loan type, HOEPA status, purchaser type, credit score, AUS, NMLS ID, channel, reverse mortgage, the cost fields: requirements 106, 107, 109 to 119).

## What this step did

Readings on the restrictive side:

- ULI: the LEI is the parameter `hmda_lei`. The loan ID is the credit request ID in capitals and digits. When that text has more than 23 characters, the loan ID is the first 23 hex digits of its SHA-256 hash. The check digits use ISO 7064 MOD 97-10. The test uses a round trip, not the worked example of Regulation C Appendix C.
- Income: the sum of `income_relied_on` of the newest statement of each applicant, divided by 1,000, rounded half up. With no figure the row is not valid.
- Occupancy, lien status and census tract come from the first collateral that AR-02 calls a Regulation C dwelling, else the first collateral.
- A row is valid only when each required field is present and the monitoring information of each applicant is not empty.
- A locked quarter does not take a new build.

## Proposed change

Add the FIG mapping to section E, with its source. The operator decides.

## Resolution

Deferred. The mapping needs the current FIG and a compliance review. This project does not do it. The note after the table of OI-09 to OI-11 in Part III now says that the register keeps internal codes. The compliance officer must supply and confirm the mapping before a real filing.

Step `e05-hmda-lar-file` of plan role-pilot added `data/reference/hmda_fig_codes.csv` for the register file. The mapping is not complete for the built fields, so this issue stays deferred. The values with no code are: loan purpose `refinancing`, occupancy `not_a_dwelling`, sex `not_provided`, ethnicity and race. No compliance officer confirmed the other codes. See the issue `e05-hmda-lar-file.md`.

Later work added dated FIG layouts, mappings and bounded local edits. The draft remains subject to unresolved edits, evidence gaps and compliance review. See the FIG review in `s01-spec-revision-3-code-followups`; the earlier statement that the register only keeps internal codes is historical.

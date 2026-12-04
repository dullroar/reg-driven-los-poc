# Issue: the register row keeps internal codes; the official numeric codes are not mapped (requirements 105 to 120)

Step: c14-reports. Specification: Part I section E, requirements 080 and 105 to 120, gate G-08.

## What the specification says

The numeric codes of the Filing Instructions Guide (FIG) are marked **[U]**. The specification does not give the
mapping, and no lawyer or compliance officer has confirmed one.

## What the step builds

The register row (`src/los/reports/hmda.py`, `build_row`) keeps the internal codes. The action taken also has its
external code from the code set `ActionTaken` (`action_taken_external`).

These fields still need the official mapping before a real filing:

- `loan_purpose` (home purchase, home improvement, refinancing, other).
- `occupancy` (principal residence, second residence, investment).
- `lien_status` (the internal lien position is a number; the FIG has its own codes).
- `business_purpose_flag` (Yes or No in the FIG).
- `action_taken_external` (only the codes in `code_sets.csv`; the check is still open).
- Every monitoring field (`ethnicity`, `race`, `sex`, `age`): the row copies the values that the restricted store
  gives. The FIG uses numeric codes and the aggregate and disaggregated categories of Regulation C Appendix B.
- The fields that the step does not build: loan type, HOEPA status, purchaser type, credit score, AUS, NMLS ID,
  channel, reverse mortgage, and the cost fields (requirements 106, 107, 109 to 119).

## Other readings that the step settled on the restrictive side

- ULI: the LEI is the parameter `hmda_lei`. The loan ID is the credit request ID in capitals and digits. When that
  text has more than 23 characters, the loan ID is the first 23 hex digits of its SHA-256 hash. The check digits use
  ISO 7064 MOD 97-10. The test uses a round trip (`check_uli`), not the worked example of Regulation C Appendix C.
- Income: the sum of `income_relied_on` of the newest statement of each applicant, divided by 1,000, rounded half up.
  The register has no row income when no statement has the figure: the row is not valid.
- Occupancy, lien status and census tract come from the first collateral of the credit request that AR-02 calls a
  Regulation C dwelling, else the first collateral.
- A row is valid only when each required field is present and the monitoring information of each applicant is not
  empty. An applicant that declined must have the declination recorded in the monitoring store.
- A locked quarter does not take a new build.

## Proposed change

Add the FIG mapping to section E, with its source. The operator decides.

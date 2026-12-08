---
id: e05-hmda-lar-file
spec_ids: ["080", "105", "106", "108", "109", "112", "115", "120", "G-08"]
kind: gap
status: deferred
---
## What the specification says

Section E lists the HMDA register data (requirements 105 to 120). Requirement 080 makes the register entry. The specification does not give the file layout, the codes or the fields of the Filing Instructions Guide (FIG). It marks the codes **[U]**.

## The problem

The FIG for data of 2027 and the specification do not agree at these places.

- Loan purpose (field 6): the FIG has code 31 for refinancing and code 32 for cash-out refinancing. The product has only `refinancing`.
- Occupancy (field 9): the product has `not_a_dwelling`. The FIG has no such code.
- Ethnicity and race (fields 19 to 50): the FIG has numeric codes. The specification gives no code list, and the product stores a record with no codes.
- Sex (field 51): the FIG code for "not provided" is only for mail, internet or telephone applications. The product value `not_provided` does not say the channel.
- Co-applicant (fields 25 to 56): the register row does not keep which party is the applicant.
- Rate spread (field 59): the FIG asks for a value or `NA` for each entry. The register keeps the value only for a higher-priced mortgage loan.
- Collection method (requirement 109): the FIG has one field for each of ethnicity, race and sex. The specification names one item.
- The FIG has fields that the register does not keep and that `deferred.csv` does not list. Examples: property address, state, county, construction method, total units, credit score, reasons for denial, interest rate, loan term, property value.
- Requirements 112 (credit scoring model) and 115 (application channel) are not deferred, but the register does not keep them.
- The transmittal sheet has fields for the institution and a contact person. The specification does not name them.

## What this step did (the working assumption, the more restrictive reading)

- The file has the layout of the FIG: 15 fields for the transmittal sheet and 110 for each entry.
- A field with no value, or with no equal code, stays empty. The product writes no `NA`, no `Exempt` and no code that it must guess.
- The gap list names each empty field. The page says that a file with gaps cannot be filed.
- With one applicant, the file gives the "no co-applicant" codes. With two or more, the applicant and co-applicant demographic fields stay empty.
- The register rows and the gate G-08 did not change.

## Proposed change to the specification

In section E, state that the register keeps each field of the current FIG, or give the list of the fields that are out of scope. Add the code list for ethnicity and race (Regulation C Appendix B). Keep the party that is the applicant in the register entry. Name the transmittal sheet data as institution parameters. A compliance officer must confirm the codes.

## Resolution

Deferred: owner to decide, with a compliance officer. Revision 3 added to section 4 the rules for an absent value, the applicant party and the transmittal sheet data. It added no code list, because no verified source is in the repository (OI-09). Code follow-up: `s01-spec-revision-3-code-followups`, item 9.

Question: must the register keep each field of the Filing Instructions Guide? Options: (a) yes, and add the field and code lists after a check against the current guide; (b) no, list the fields that are out of scope; the file then stays not ready to file.

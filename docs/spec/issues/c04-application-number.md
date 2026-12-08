---
id: c04-application-number
spec_ids: ["001", "F-3"]
kind: gap
status: applied
---
## What the specification says

Requirement 001 is "Unique application identifier", at application receipt. The application data of section 3.3 has `application_id`. It is assigned at the first contact that could become an application, and it holds no applicant data.

## The problem

The identifier that the product makes has 32 characters. A person cannot read it to a customer or find it in a list. The specification does not say that a second identifier for people can exist, which form it has, or who sets it.

## What this step did (the working assumption, the more restrictive reading)

- `application_id` stays the identifier of requirement 001. It does not change. Each address and each operation takes it.
- A new attribute of `application`, `application_number`, class D, requirement 001. Only the product sets it. A user cannot record or change it. It holds no applicant data.
- The form is `A-<year>-<four digits>`. The number counts up from 0001 in each year. Two applications never have the same number.
- For a new application, the year is the year of the clock of the institution. It is not the year of a receipt time that a user gives.
- An application that has no number (the demonstration data) gets one at the load of the seed, in the order of the application IDs. Its year is the year of its receipt.
- After 9999 applications in one year, the number gets a fifth digit. The product does not refuse an application and does not use a number again.

## Proposed change to the specification

In section 3.3, add `application_number`, class D, requirement 001: a unique number that a person can read. Say that the product sets it, that it does not change, that it holds no applicant data and that it does not replace `application_id`. Leave the form to the institution.

## Resolution

Applied in revision 3, as proposed. Section 3.3.

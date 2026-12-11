---
id: c10-notices-rest-n08-content-deferred
spec_ids: [N-08]
kind: gap
status: applied
---
## What the specification says

N-08 is the Loan Estimate and the Closing Disclosure, "per §§ 1026.37 and 1026.38". The specification marks the content **[U]**.

## The problem

The two forms are large and regulated. They have exact layouts, wording and calculations (for example, the cash to close table, the loan costs by section, the comparisons and the total interest percentage). The specification does not list the content items.

## What this step did (the working assumption)

Each form is a plain summary sheet. Its first line is: `Summary for the demonstration. This is not the regulatory form.` The sheet prints the loan amount, the term, the interest rate, the APR (or "not yet recorded"), the payment frequency, the fees with the tolerance bucket of each, the total of the fees and the dates (first payment, maturity, and rate lock end or consummation).

## Deferred content

- The full page layout of Forms H-24 and H-25 and the wording of the model forms.
- The loan costs and other costs by section, the cash to close table, the adjustable payment table and the escrow account section.
- The comparisons table and the total interest percentage.
- The contact information, the confirm-receipt section and the other required statements.
- A change in the Closing Disclosure against the last Loan Estimate.

## Proposed change to the specification

List the required content items of §§ 1026.37 and 1026.38 that the product must print, or state that the product only produces a summary sheet.

## Resolution

Applied, by the second option. Section 8 says that the proof of concept prints a summary sheet only and lists what the sheet shows and what is not built. The regulatory content of §§ 1026.37 and 1026.38 stays **[U]**. A product for real use needs that list; the operator must decide when to build it.

## Revision 4 specification resolution

Section 8 lists the planned disclosure content. Existing summary output remains a demonstration until steps `t03` through `t10` and `t13` implement and verify the applicable content. Official form layout and unchecked source readings remain outside this resolution.

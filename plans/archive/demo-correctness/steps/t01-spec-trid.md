---
id: t01-spec-trid
status: done
depends_on: [d05-checkpoint]
touches:
  - docs/spec/regulation-driven-loan-origination-requirements.md
  - docs/spec/CHANGELOG.md
  - docs/spec/issues
  - docs/spec/deferred.csv
  - docs/institution
  - data/reference
  - tests
  - docs/data-dictionary.md
  - docs/glossary.md
  - plans/archive/demo-correctness/records
lane: none
gate: python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_issues.py && python3 scripts/gen_data_dictionary.py --check && python3 scripts/check_context.py && python3 scripts/dev.py check
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-11T17:42:22Z"
evidence: gate passed 2026-12-11 (driver-verified)
---

# Specify the content of the Loan Estimate and the Closing Disclosure, the tolerances, the APR and escrow

## Why

The product decides TRID coverage and the nine timing rows. It prints only summary sheets, computes no tolerance and handles only regular APR cases. The owner put the content in scope (decision D-11).

## Read first

- `plans/archive/demo-correctness/reference/owner-decisions.md`, rows D-1 and D-11. `plans/archive/demo-correctness/reference/trid-loan-estimate.md`, `plans/archive/demo-correctness/reference/trid-closing-disclosure.md` and `plans/archive/demo-correctness/reference/apr-finance-charge-escrow.md`: each section.
- `docs/spec/issues/c10-notices-rest-n08-content-deferred.md` and `docs/spec/issues/c01-calc-apr-scope.md`.
- `docs/spec/deferred.csv`: rows 119, 120 and 132. `plans/archive/demo-correctness/records/claims-sweep.md`.
- Specification: Part I rows 050, 057, 058, 068 to 070, 077 and 078; section 3.7; section 7.2 (DL-01 to DL-07b); section 8 (N-08).

## Change

- Scope: the product builds the content of the two disclosures as data and prints each item. It does not copy the page layout of forms H-24 and H-25. Say so in section 8. **[P]**
- Section 3.7: a fee has the section of the Loan Estimate that holds it, who gets it, who pays it, if the consumer could shop for the service, and if the consumer chose a provider from the written list. The tolerance class of a fee comes from those facts.
- Section 8: list each content item of the Loan Estimate and of the Closing Disclosure with its paragraph, in two tables. Mark the items that apply only to some loans.
- Tolerances (077, 078): the baseline, the reasons that let a revised estimate change the baseline, the comparison at the Closing Disclosure, the excess, the refund and the event EV-16 that the product now derives. DL-03: confirm or correct the timing of the written list of providers.
- APR (050): the odd first period, the odd final payment, irregular schedules and several advances, with the accuracy tolerance. The finance charge, the amount financed, the total of payments and the total interest percentage.
- Corrected Closing Disclosure: the product decides from the data if a change needs a new waiting period (DL-06).
- Escrow estimate (132): the estimate of taxes and insurance, the initial deposit and the cushion. Tie it to DL-17 and to the RESPA escrow requirements of step `c01-spec-respa`.
- HMDA cost fields (119): which amount of the Closing Disclosure feeds each field.
- Set the two issue files to `applied`.
- The regulation text in the reference notes decides. You have no web access, so do not cite a paragraph that the notes do not hold. Where a note says `NOT VERIFIED` or "inference of the author", mark the specification text **[U]** and write an issue file with the status `deferred` for the owner.
- Mark the text of an owner decision **[P: owner decision 2026-12-09; counsel to confirm]**.
- Give each new rule, deadline, notice, gate condition and acceptance test the next free number of its kind, unless this step names the number. Add each new ID to `plans/archive/demo-correctness/records/new-ids.md` with one line that says what it is. Later steps read that file.
- Section 3 and section 4 are also data. For each attribute, entity and code that you add there, add the catalog row in your own files `data/reference/attributes.d/<step-id>.csv`, `data/reference/code_sets.d/<step-id>.csv` and `data/reference/entities.d/<step-id>.csv`. Then run `python3 scripts/gen_data_dictionary.py`. A new `OI-` item needs a row in `docs/institution/decisions.csv`.
- Add each acceptance test to section 11 with its inputs and its expected result. Take the cases from the "Test cases" section of the reference note where it has them.
- Add the changes to the entry of revision 4 in `docs/spec/CHANGELOG.md`.
- Change no product code. Do not remove a row of `docs/spec/deferred.csv`: the code step that builds a requirement removes its row.

## Done when

- Each content item of the two notes has a row in the specification.
- The tolerance, APR, escrow and comparison rules have acceptance tests with the numbers of the notes.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

- 2026-12-11: The driver ran the full gate above on `b4a53fe`. The catalog, parameter, issue, dictionary, context, scope, and secret checks passed, with 4,569 tests and 23 subtests.
- This step specifies data and content, not the official forms. It reserves AT-61 through AT-80. Existing deferred rows stay until the applicable implementation step proves the behavior. Keep exact calculation evidence separate from printed rounding. Use actual consummation for EV-16. The [source check](../records/t-source-audit.md) and `t01-trid-unverified` retain the remaining qualifications.

## Resume notes

- Read the TRID rows in the [primary source check](../records/t-source-audit.md). Carry the checked boundaries into the relevant calculation and disclosure acceptance cases.

---
id: b01-spec-credit-structure
status: done
depends_on: [a16-checkpoint]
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
claimed_at: "2026-12-10T14:31:34Z"
evidence: gate passed 2026-12-10 (driver-verified)
---

# Specify guarantees, the organization, classifications, HVCRE reclassification and the rating scale

## Why

The owner put five deferred items in scope (decision D-16). The specification has only one line for each of them.

## Read first

- `plans/archive/demo-correctness/reference/owner-decisions.md`, row D-16 and its working reading. `plans/archive/demo-correctness/reference/fca-credit-structure.md`: each section.
- `docs/spec/deferred.csv`: rows 027, 028, 041, 114 and 150. `docs/spec/issues/c08-decision-risk-rating-scale.md`.
- Specification: Part I rows 027, 028, 041, 042, 114 and 150; section 3.11; section 5 (AR-15, AR-19); section 4.

## Change

- 027, guarantees and other credit enhancements: define the data of a guarantee (the guarantor, the type, the covered amount or percent, the conditions, the dates, the document). Write the rules that the note supports: the signature rule of Regulation B for a guarantor, and the effect of a guarantee on the lending limit (AR-15). The capital treatment stays out of scope (OI-11): keep only the data items.
- 028, organization: the originating institution, the office and the loan officer are facts of an application. The originator identifier of requirement 114 is a fact of the loan officer. Say which items a regulation demands and which are an institution choice.
- 041, classification: an industry, an agricultural commodity and a business activity class for a credit request. Say if a regulation gives the code list. If not, the list is an institution choice **[P]** with a small fictional list.
- 150, HVCRE reclassification: the event, the two conditions with their evidence, the person who approves, the new run of AR-19 and the new risk weight.
- 042, rating scale: the working reading of D-16: 14 grades, the map to the Uniform Classification System, and the same scale in the delegations. The note says which rows of the map an official source confirms: mark the others **[U]**. The note also names a loss-given-default rating: record it as a fact with a code set, and mark its tiers **[U]** where the note could not verify them.
- Set the issue `c08-decision-risk-rating-scale` to `applied`.
- The regulation text in the reference notes decides. You have no web access, so do not cite a paragraph that the notes do not hold. Where a note says `NOT VERIFIED` or "inference of the author", mark the specification text **[U]** and write an issue file with the status `deferred` for the owner.
- Mark the text of an owner decision **[P: owner decision 2026-12-09; counsel to confirm]**.
- Give each new rule, deadline, notice, gate condition and acceptance test the next free number of its kind, unless this step names the number. Add each new ID to `plans/archive/demo-correctness/records/new-ids.md` with one line that says what it is. Later steps read that file.
- Section 3 and section 4 are also data. For each attribute, entity and code that you add there, add the catalog row in your own files `data/reference/attributes.d/<step-id>.csv`, `data/reference/code_sets.d/<step-id>.csv` and `data/reference/entities.d/<step-id>.csv`. Then run `python3 scripts/gen_data_dictionary.py`. A new `OI-` item needs a row in `docs/institution/decisions.csv`.
- Add each acceptance test to section 11 with its inputs and its expected result. Take the cases from the "Test cases" section of the reference note where it has them.
- Add the changes to the entry of revision 4 in `docs/spec/CHANGELOG.md`.
- Change no product code. Do not remove a row of `docs/spec/deferred.csv`: the code step that builds a requirement removes its row.

## Done when

- Each of the five items has data definitions, rules and acceptance tests in the specification.
- Each sentence that no regulation supports has the mark **[P]** or **[U]**.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

## Resume notes

- Read the [primary source check for guarantees and HVCRE](../records/b01-source-audit.md). Correct the abbreviated readings on borrower signatures, attribution and reclassification before setting the acceptance cases.

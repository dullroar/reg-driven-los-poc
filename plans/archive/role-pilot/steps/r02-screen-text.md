---
id: r02-screen-text
status: done
depends_on: [r01-container-files]
touches:
  - src/los
  - tests
  - docs/job-aids/walks
  - docs/job-aids/images
  - docs/api.md
  - docs/openapi.json
  - plans/archive/role-pilot/records/screen-text-repairs.md
  - data/reference/system_tables.d/r02-screen-text.csv
  - tests/api/operation_roles.d/r02-screen-text.csv
lane: none
gate: python3 scripts/dev.py run -- python tools/capture_screens.py --all && python3 scripts/dev.py run -- python tools/capture_screens.py --check && python3 scripts/check_terms.py src/los/web/templates && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/check_api_parity.py --docs && python3 scripts/check_context.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-08T22:35:29Z"
evidence: gate passed 2026-12-08 (driver-verified)
---
# Repair the screen text and the reports that the new-eyes audit found wrong

## Why

In step `v03-container-audit`, seven agents with no history of the plan followed the seven job aids in a browser against the container. Each task could be done. They found screens that break `plans/archive/role-pilot/reference/screen-standard.md` (raw machine text, code values instead of labels, `snake_case` tokens and IDs as text, technical errors), two reports with wrong content, and a parameter change that cannot record its source. This step repairs them. Section 1.2 of the specification gives each parameter a source, and IC-7 says that each change is logged.

## Read first

- `plans/archive/role-pilot/reference/screen-standard.md` (the rules for a screen; lines about code values, "Not recorded", IDs and errors).
- The demonstration data after `python3 scripts/dev.py run -- los demo` (or the database that `tools/capture_screens.py` makes). The application numbers below are those of the demonstration data.

## Findings to repair

For each finding: first reproduce it and write a test that fails because of it (a page test under `tests/web` or a unit test). Then make the smallest repair. If you cannot reproduce a finding, write so in the record and go to the next one.

1. **Raw text of a missing fact.** The "Why" of a determination, the "Older versions" of a determination, the "Open tasks" list (home page, application page, tasks page) and the risk-based pricing line of an application show machine text such as `party:Marisol T. Penrose:owns agricultural land is not known`, `credit report:(a record):used in decision is not known`, `application:A-2027-0028:notice recipient party id is not known`, `collateral:a record:attached to real property`, and "The decision used credit reports a record". Show the label of the attribute and a plain name of the subject, for example "Not known: Owns agricultural land (Marisol T. Penrose)". No `(a record)`, no `a record`, no `snake_case`. The probable source is the text of a missing fact in `src/los/rules/base.py` and its display in `src/los/web`.
2. **Code values instead of labels** in the compliance file and its tables (A-2027-0014, A-2027-0018): "The outcome of AR-16 is: not in sfha", "not hvcre", "rural home", "valuation", "regime a", and "Regime a" in an Outcome column. Use the label of the outcome, the same label that the application page shows.
3. **`snake_case` and IDs as text.** The edit page of a record has the title "Edit collateral_link 8b889aaf…" (reached from the lien record of an application). The page that says why a field exists shows `collateral.has_structure` and a raw Markdown table row (`| has_structure | Tri | … | M | 151 |`). Use the label of the entity and of the attribute; show the row as a table or as plain sentences.
4. **Technical error on the notice preview.** As an Examiner, the notice page of A-2027-0016 has "Preview"; it shows "the application A-2027-0016 Harriet V. Osgood has no credit decision for N-01". An error says what is wrong and what to do, in the words of the screen (screen standard). Write it as a plain sentence that starts with a capital letter, for example "This notice needs a credit decision. The application has none yet."
5. **Duplicate reason.** The "Reasons" of A-2027-0010 on the compliance dashboard list "A legal deadline is missed: Notify applicant of action taken (regime A) … DL-08" two times. The second row is the deadline of regime B. Each reason must name its own deadline. Also check "Right to receive appraisal copies (N-03)" two times in the compliance file of A-2027-0016: two sends on two dates are correct, but each line must show its date.
6. **The word "ok"** in front of "The check passes now." on the decision page. Remove the token.
7. **"Reasons confirmed by: Nobody yet"** on a decision that is an approval (A-2027-0013, A-2027-0022, A-2027-0023). Show that line only for a denial and a counteroffer.
8. **Daily job summary** shows "No application" where the count is zero. Show the number 0, or a sentence.
9. **Help page link to the glossary.** `/help/<role>` has a link `../glossary.md` that gives 404. Make the help page link to the glossary in a way that works in the product (a route that shows `docs/glossary.md`, or the same text in the help).
10. **Overrides report date.** In "Overrides and exceptions" and in the "Report to the board", an override requested on 2027-03-03 shows the date 2027-02-22 (the date of the determination). Show the date of the request, and the date of the approval when there is one.
11. **Report to the board.** The job aid of the Compliance Specialist says that the report shows overrides, underwriting exceptions and compensating controls. The report shows only overrides. Add the parts for the exceptions and the compensating controls, each with the words "Not recorded" or a sentence when there is none.
12. **Source of a parameter change.** The proposal form of a parameter (Administration, Parameters) has only "New value" and "Effective from". After the approval, the new version shows the source "change (a record)". Section 1.2 of the specification gives each parameter a source. Add a required field "Source" (a citation or a decision of the institution) to the proposal (`parameters.propose`, its form and its API body), store it, and show it on the version. Remove the placeholder `(a record)`. Also show "Approved by" as the label of the user, not "reference-load", for the versions that the reference data loaded: use the words "Loaded from the reference data".
13. **Form labels after their boxes.** The Credit Analyst saw labels after their input boxes on the decision page (the underwriting standard fields "Name of the standard", "Measured value", "Threshold of the standard", "Is the standard met?", the "Terms" fieldset and "Risk rating"). Check the order in the HTML and with a screenshot. A label must come before its box and be tied to it (`<label for>`). Repair it if the order is wrong.

When a repair changes a text that a walk expects, change the walk in `docs/job-aids/walks/`. Do not change the job aid text (`docs/job-aids/*.md`): the next step `r03-glossary-and-aids` does that. Run `python3 scripts/dev.py run -- python scripts/gen_api_docs.py` when an operation changes.

## Do not change

- The meaning of a rule, a deadline or a gate. A check, to make it pass. Files outside `touches`. The `gate` command. The job aid text.

## Done when

- Each finding is repaired with a test, or the record says why it could not be reproduced.
- The gate passes.

Write `plans/archive/role-pilot/records/screen-text-repairs.md`: for each finding, the test, the repair, and the files.

## Record

2026-12-08. Each part of the `gate` command ran from the repository root and passed: `capture_screens.py --all` and `--check`, `check_terms.py`, `gen_api_docs.py --check`, `check_api_parity.py --docs`, `check_context.py` and `dev.py check`.

The record of each finding is `plans/archive/role-pilot/records/screen-text-repairs.md`.

Decisions that later steps need:

- `parameters.propose` needs the field `source`. `test-cases/cases.py` does not send it yet. A step that names `test-cases/` must add it before the next system test cycle.
- The label of the new field is "Source (a citation or a decision of the institution)". The report to the board has three parts. The glossary page is `/help/glossary`. Step `r03-glossary-and-aids` can use these texts.

## Resume notes

(none)

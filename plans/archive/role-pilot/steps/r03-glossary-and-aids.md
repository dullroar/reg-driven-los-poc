---
id: r03-glossary-and-aids
status: done
depends_on: [r02-screen-text]
touches:
  - docs/glossary.md
  - docs/job-aids
  - plans/archive/role-pilot/records/glossary-and-aids.md
  - data/reference/system_tables.d/r03-glossary-and-aids.csv
  - tests/api/operation_roles.d/r03-glossary-and-aids.csv
lane: none
gate: python3 scripts/dev.py run -- python tools/capture_screens.py --all && python3 scripts/dev.py run -- python tools/capture_screens.py --check && python3 scripts/check_ste.py docs/job-aids docs/glossary.md && python3 scripts/check_terms.py docs/job-aids docs/glossary.md src/los/web/templates && ! grep -rl "Known problem:" docs/job-aids --include=*.md && python3 scripts/check_context.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-08T23:25:13Z"
evidence: gate passed 2026-12-08 (driver-verified)
---
# Complete the glossary and make each job aid match the screens

## Why

In step `v03-container-audit`, seven agents with no history of the plan followed the seven job aids against the container, with only the job aid, its images and the glossary. Each task could be done. They found steps that cannot be done exactly as written, and many words and abbreviations on the screens that the glossary does not explain. The screen standard says: no abbreviation that the glossary does not hold, and one word for one thing. Step `r02-screen-text` repaired the screen text first.

## Read first

- `plans/archive/role-pilot/reference/screen-standard.md`, `docs/glossary.md`, each `docs/job-aids/Job Aid-*.md` and its walk in `docs/job-aids/walks/`.
- `plans/archive/role-pilot/records/screen-text-repairs.md` (what `r02-screen-text` changed on the screens).

## Change

### Glossary

Add an entry, in the style of the glossary, for each term below that is on a screen or in a job aid and is not in the glossary yet. Check each against the screens (`src/los/web/templates`, the labels in `data/reference`) and use the words of the screen. A legal term gets its source (the regulation) when the specification gives one. Do not invent a meaning: when the specification or the code does not say what a term means, write what the screen does with it.

- Abbreviations: USPAP, LTV, debt service coverage, NFIP, SFHA, SFHDF, BD-G, BD-P, CD (calendar days), EIR, Reg B, Reg Z (and "Regulation B", "Regulation C", "Regulation Z" as the full names), ULI, LEI, CECL, Call Report, APOR, rate spread, TRID, DT-1 (as "the rule for an outcome that is not determined"), and each other abbreviation that a screen shows.
- Regime A, Regime B, Regime C of the Regulation B notice rule (AR-06): what each means, and that "Regime C" is not Regulation C. Explain the difference between this use of "regime" and the regimes of the compliance marks.
- The marks "In compliance", "Attention", "Out of compliance", "Does not apply"; "Not determined" and `indeterminate`; "to verify" (Regulator, Receiver).
- The field classes "Legal requirement" and "Election", and the numbers in brackets next to a field (the requirement number of the specification), and "Requirement NNN".
- The parameter page columns "Mark" ("Checked in the regulation", "Choice of the project") and "Decision".
- Collateral link, duty pair, compensating control (check), relied-on valuation, decision basis, value basis ("As is", "As completed", "As stabilized"), the approaches (sales comparison, income, cost), credential and credential issuer, "Qualified internal", legal description, dwelling units, construction method, target value, designated loan, lien position, mortgagee clause, private policy basis, accrual basis, general ledger account, risk weight, CECL segment, Funded, escalation task, closed as incomplete, payee verification, underwriting standard, measured value, threshold, existing exposure, eligibility class, scope of financing, intent to proceed, notice recipient of the application, respond by, cure days, data snapshot, template version, fingerprint of the text, tolerance bucket, rule version, evaluated at, older versions, trigger event, met by, the risk rating scale (which number is weakest).

### Job aids

Repair each point. Then run the walks again: each image comes from a walk.

1. **Other Roles.** A signed-in user cannot reach the start page from Home. Tell the reader how to get to the start page to change the user (for example: click **Sign out**; the start page opens). Give each task that needs another user its own "Start as …" step, also Task 8 ("Change a parameter with a second Administrator"), which now works only if the reader is still the Administrator of Task 7. Step 12 of the release task says "Select **Lien position confirmed**"; the screen has a check box: say "Select the check box". After "Advance the clock", say whether to set the clock back.
2. **Compliance Specialist**, "See how a change of a regulation enters the product", step 5: the Administrator has no link **Compliance**. Give the path of the Administrator (Administration, Parameters, the parameter). The proposal form now has a field **Source** (step `r02-screen-text`): tell the reader what to enter.
3. **Customer Service Rep.** The job aid says that a legal entity has no link **Credit reports**. The screen shows a link **Credit report** that opens a form to record a report by hand. Say what the screen does.
4. **Loan Officer**, "Read the conditions before closing" (A-2027-0017): the table has no row "Not determined yet", and "Lending limit check before commitment (DL-34)" is already "Met". Make the task match the demonstration data: use a row that is open, or say what the reader sees. The choices in "Condition that is met" use other words than the rows of the table: tell the reader which choice matches which row. "Give the Loan Estimate": say that the form to record the receipt is on the page of the sent notice, and how to get back to it ("Open" in "Sent notices").
5. **Examiner.** The Notices page has a link **Preview**; say that it only shows the text and changes nothing. In "Read the compliance records of the booked loan", the Loan Estimate line starts with "Notice received", not "Notice sent": say which lines to read. The final-status determination page says "The application has a final status. You cannot request an override.": add that message to "What the product stops". Say where to find the text of a regulation from its citation.
6. **Credit Analyst.** For "Not determined" (A-2027-0021, AR-06), say who records the missing fact (the Loan Officer or the Customer Service Rep) and that the Analyst asks them. For the authority stop, say that the exposure in the message is the total of the borrower (the lending limit check), not the request.
7. **Each job aid:** each word in the job aid is in the glossary or is a technical name (screen standard). Where a screen shows a code that the reader needs, the job aid says what it means or points to the glossary.

Write `plans/archive/role-pilot/records/glossary-and-aids.md`: the terms added, and each job aid change.

## Do not change

- The product (`src/`). A check, to make it pass. Files outside `touches`. The `gate` command.

## Done when

- The gate passes.

## Record

(none yet)

## Resume notes

State: partial. The record is `plans/archive/role-pilot/records/glossary-and-aids.md`.

Done:

- Job aid repairs 1 to 6, with their walks. The seven job aid walks and the sample walk passed.
- Draft glossary rows in the record.

Not done:

- The glossary. It is made from `data/reference/terms.csv`, and a test requires that the two are equal. That CSV is not in `touches`.
- Job aid point 7, which needs the glossary.
- The check of some draft meanings, and the search of the screens for more abbreviations.

Decision that the orchestrator must make: add `data/reference/terms.csv` to `touches`. Keep the commit of this branch; the next agent continues from it.

Warning: the gate does not examine which terms the glossary holds. A gate that passes does not show that this step is done.

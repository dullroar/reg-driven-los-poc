---
id: r04-glossary-terms
status: done
depends_on: [r03-glossary-and-aids]
touches:
  - data/reference/terms.csv
  - docs/glossary.md
  - plans/archive/role-pilot/records/glossary-terms.md
  - data/reference/system_tables.d/r04-glossary-terms.csv
  - tests/api/operation_roles.d/r04-glossary-terms.csv
lane: none
gate: python3 -c "import sys; t=open('docs/glossary.md', encoding='utf-8').read().lower(); need=['uspap','ltv','debt service coverage','nfip','sfha','sfhdf','bd-g','bd-p','cecl','call report','lei','regime a','regime b','regime c','legal requirement','election','collateral link','duty pair','funded','value basis','qualified internal','target value','risk weight','escalation task','cure days','tolerance','rule version','designated loan','to verify']; miss=[w for w in need if w not in t]; print('missing:', miss); sys.exit(1 if miss else 0)" && python3 scripts/check_terms.py --glossary && python3 scripts/check_terms.py docs/job-aids docs/glossary.md src/los/web/templates && python3 scripts/check_ste.py docs/glossary.md && python3 scripts/check_context.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-09T00:02:40Z"
evidence: gate passed 2026-12-09 (driver-verified)
---
# Put the missing terms in the glossary

## Why

Step `r03-glossary-and-aids` repaired the job aids but could not change the glossary: `docs/glossary.md` is made from `data/reference/terms.csv`, and that file was not in its `touches`. It drafted the rows in `plans/archive/role-pilot/records/glossary-and-aids.md` ("Draft terms") and listed rows that need a check ("Rows to confirm"). The new-eyes agents of step `v03-container-audit` did not understand these words on the screens and in the job aids.

## Read first

- `plans/archive/role-pilot/records/glossary-and-aids.md`: "Draft terms" and "Rows to confirm".
- `data/reference/terms.csv`, `docs/glossary.md`, `scripts/check_terms.py`, `plans/archive/role-pilot/reference/screen-standard.md`.
- For the meaning of each term: the specification (`docs/spec/regulation-driven-loan-origination-requirements.md`), the labels in `data/reference/`, and the screens in `src/los/web/templates`.

## Change

1. For each row of "Draft terms": check the meaning against the specification, the reference data or the screen. Correct a meaning that is wrong. When no source says what a term means, write what the screen does with it, and do not invent a legal meaning. Give the regulation when the specification gives one. Do the rows of "Rows to confirm" with special care.
2. Add the rows to `data/reference/terms.csv` in its format (`term,definition,do_not_use,kind`; `kind` takes the values that the file uses already, for example `technical_name`). Keep the file sorted as it is.
3. Search the screens (`src/los/web/templates`, the labels in `data/reference/`) and the job aids for each other abbreviation or term that the glossary does not hold, and add it. Each word in the gate command must be in the glossary.
4. Run `python3 scripts/check_terms.py --write-glossary`, then `python3 scripts/check_terms.py --glossary`.
5. Write `plans/archive/role-pilot/records/glossary-terms.md`: the terms added, the source of each meaning, and each meaning that you corrected.

## Do not change

- The product (`src/`), the job aids, a check, the `gate` command, or a file outside `touches`.

## Done when

- The gate passes.

## Record

Date: 2026-12-08.

Command: the `gate` command of this step, from the repository root.

Result: pass. No term of the gate is missing. The checks of terms, of Simplified Technical English and of context passed. `python3 scripts/dev.py check` passed: lint and 3160 tests (17 minutes).

Decisions that later steps need:

- The glossary has 101 new terms. The sources and the corrected meanings are in `plans/archive/role-pilot/records/glossary-terms.md`.
- Some meanings have no source in the repository. The record marks them "General". A person who knows the subject must confirm them.
- The screens show "Election" for class E, but the specification names that class "Evidence". The glossary says both. A later step or the owner decides the screen label.
- The deadline panel shows "Specific business days". The specification says "precise business day".

## Resume notes

(none)

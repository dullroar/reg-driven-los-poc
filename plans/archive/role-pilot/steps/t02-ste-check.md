---
id: t02-ste-check
status: done
depends_on: [t01-terms]
touches:
  - scripts/check_ste.py
  - data/reference/ste_words.csv
  - tests/tools/test_check_ste.py
lane: scripts
gate: python3 scripts/dev.py test tests/tools && python3 scripts/check_ste.py docs/glossary.md && python3 scripts/check_context.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-07T19:18:05Z"
evidence: gate passed 2026-12-07 (driver-verified)
---
# Write the check of Simplified Technical English for text for people

## Why

The owner wants Simplified Technical English (ASD-STE100) in each text for a person. A person or a model can write it, and a script can catch the common faults. The script does not prove that a text is correct STE. It finds the faults that a rule can find.

## Read first

- `plans/archive/role-pilot/reference/screen-standard.md`, part 1.
- `AGENTS.md`, standing rule 3.
- The record of step `t01-terms`.

## Change

- Write `scripts/check_ste.py`. It takes Markdown files. It reads the text outside code blocks, code spans, tables of data and link addresses. It reports, with the file and the line:
  - a sentence of a numbered step with more than 20 words;
  - each other sentence with more than 25 words;
  - a numbered step that does not start with a verb of the list of instruction verbs (for example "Click", "Select", "Type", "Open", "Read", "Make sure") or with a condition ("If ...", "When ...") before the verb;
  - a numbered step with two instructions that "and then" or "; " joins;
  - a paragraph with more than six sentences;
  - a word or a phrase of `data/reference/ste_words.csv`.
- Write `data/reference/ste_words.csv` with the columns `avoid,use,reason`. Give it 60 rows or more of common words that STE writers replace with a simple word (for example "utilize" to "use", "in order to" to "to", "prior to" to "before", "commence" to "start", "terminate" to "stop"), and the passive forms that a rule can find with low error ("is required to be", "must be done by"). Do not copy the dictionary of the ASD-STE100 document: it has a copyright. Write the list from general knowledge of plain technical English.
- A line can carry the mark `check_ste: ignore` in a comment with a reason. The text of a regulation in a quote block is never checked.
- The option `--max-problems N` lets a caller accept a count of problems. The default is 0.
- Write tests on small samples for each rule.

## Do not change

- The documents that exist. Many of them do not pass this check, and this plan does not rewrite them. The job aids and the new documents of this plan must pass. Files outside `touches`. The `gate` command.

## Done when

- `python3 scripts/check_ste.py docs/glossary.md` passes.
- The gate passes.

## Record

2026-12-07. Each part of the gate passed, run as one command for each part:

- `python3 scripts/dev.py test tests/tools`: 122 passed.
- `python3 scripts/check_ste.py docs/glossary.md`: 0 problems.
- `python3 scripts/check_context.py`: all `ok`.
- `python3 scripts/dev.py check`: lint passed, 1960 tests passed.

`scripts/AGENTS.md` is not in `touches`. `scripts/build_indexes.py` changed it because of the new script, as `plan.md` ("Parallelism") says.

Decisions that later steps need:

- Each numbered item is a procedure step. Use a bullet list for a numbered list that only describes.
- The verbs that can start a step are the set `VERBS` in `scripts/check_ste.py`. Add a correct verb there when a step needs it.
- A step that starts with "If" or "When" needs a comma and then the verb: "If the page shows an error, read it."
- An indented paragraph after an empty line below a step has the limit of 25 words, not 20.
- A list item has the same limit of six sentences as a paragraph.
- The script does not read tables, quote blocks, code, comments, link addresses or front matter. A code span counts as one word.
- The list of words has no verb forms but the ones that it names. Add a form as a new row.
- The ignore mark is `<!-- check_ste: ignore <reason> -->`. A mark with no reason is a problem.
- The script reuses functions of `scripts/check_terms.py`. A change to those functions changes both checks.

## Resume notes

(none)

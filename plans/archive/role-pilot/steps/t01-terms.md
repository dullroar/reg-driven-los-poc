---
id: t01-terms
status: done
depends_on: []
touches:
  - docs/glossary.md
  - data/reference/terms.csv
  - scripts/check_terms.py
  - tests/tools/test_check_terms.py
lane: scripts
gate: python3 scripts/dev.py test tests/tools && python3 scripts/check_terms.py docs/glossary.md && python3 scripts/check_context.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-07T19:02:51Z"
evidence: gate passed 2026-12-07 (driver-verified)
---
# Write the glossary and the check of terms

## Why

The owner wants clear and consistent terms on each screen, job aid, help text and report. The screens use two or three words for one thing (finding F-11, and the list in `plans/archive/role-pilot/reference/screen-standard.md`, part 2).

## Read first

- `plans/archive/role-pilot/reference/screen-standard.md`, parts 1 and 2.
- `plans/archive/role-pilot/reference/decisions.md`, D-1 (the role labels).
- The specification, sections 0.1 to 0.3 (the marks, the obligation classes, the data types). The specification has no glossary.
- One script in `scripts/` for the form: the comment block with "Run me when:", standard library only.

## Change

- Write `data/reference/terms.csv` with the columns `term,definition,do_not_use,kind`. Start from the table of the standard. Add the role labels of D-1 and each term of the screens that a person outside the project does not know (for example "HPML", "TRID", "effective interest rate", "special flood hazard area", "delegated authority", "compensating control", "monitoring information"). `do_not_use` holds the words that the term replaces, with `;` between them. `kind` is one of `term`, `role`, `abbreviation`, `technical_name`.
- Write `docs/glossary.md` from that file: a short text on how to read it, then one table in the order of the alphabet. For the loan officer, say that many Farm Credit institutions use the name Financial Services Officer (FSO). Keep the glossary and the CSV equal: the script checks it.
- Write `scripts/check_terms.py`. It takes files or folders. For a Markdown file it reads the text outside code blocks, code spans and link addresses. For an HTML template it reads the text outside tags and outside the Jinja marks. It reports each word or phrase of `do_not_use` that it finds, with the file, the line and the term to use. A line can carry the mark `check_terms: ignore` in a comment with a reason. With `--glossary` it checks that `docs/glossary.md` holds each term of the CSV with the same definition. The exit code is 1 when it finds a problem.
- A `do_not_use` word is a problem only as a full word, with no difference between capital and small letters. Give the script a short list of exceptions in the CSV where a word has a second, correct meaning (for example "file" in "data file").
- Write tests on small samples: a clean file, a file with a forbidden word, a word in a code span, the ignore mark, a glossary that differs from the CSV.

## Do not change

- The screens and the documents that exist. Later steps apply the script to them. Files outside `touches`. The `gate` command.

## Done when

- `python3 scripts/check_terms.py --glossary docs/glossary.md` passes.
- The gate passes.

## Record

2026-12-07. Each part of the gate passed, run as one command for each part:

- `python3 scripts/dev.py test tests/tools`: 102 passed.
- `python3 scripts/check_terms.py docs/glossary.md`: 0 problems.
- `python3 scripts/check_context.py`: all `ok`.
- `python3 scripts/dev.py check`: lint passed, 1940 tests passed.
- `python3 scripts/check_terms.py --glossary docs/glossary.md`: 0 problems.

`scripts/AGENTS.md` is not in `touches`. `scripts/build_indexes.py` changed it because of the new script, as `plan.md` ("Parallelism") says. `check_context.py` fails without this change.

Decisions that later steps need:

- An exception is an item of `do_not_use` that starts with `+`, for example `+data file`. The CSV keeps the four columns.
- Each term of the CSV is correct text. For example, `credit request` does not report `request`.
- A plural is another word. The CSV names each forbidden plural.
- The ignore mark is `check_terms: ignore <reason>` in `<!-- -->` or `{# #}` on the line of the problem. A mark with no reason is a problem.
- A script cannot see a meaning. It does not check `loan` before booking, or `deadline` alone for an internal warning. It also does not check `requirement` for a condition, because `requirement` is a term.
- In an HTML template the script does not read attribute values (`title`, `aria-label`, `placeholder`) or text inside Jinja marks.
- After a change to the CSV, run `python3 scripts/check_terms.py --write-glossary`.
- On this date, `python3 scripts/check_terms.py src/los/web/templates` reports 20 problems. This step did not change the screens.

## Resume notes

(none)

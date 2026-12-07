---
id: g04-walkthrough
status: done
depends_on: [g03-wave-docs]
touches:
  - docs/walkthrough/01-fact-pattern.md
  - docs/walkthrough/02-one-rule-ar03.md
  - docs/walkthrough/03-a-deadline-dl01.md
  - docs/walkthrough/04-a-gate-g05.md
  - docs/walkthrough/05-a-notice-n01.md
  - docs/walkthrough/06-restricted-data.md
  - docs/walkthrough/07-a-change-in-the-law.md
  - docs/walkthrough/README.md
lane: none
gate: python3 scripts/check_docs.py walkthrough && python3 scripts/check_context.py
agent: script
fallback: claude
run: python3 tools/batch_wave.py apply --wave plans/los-poc/waves/docs.json --step g04-walkthrough
claimed_by: claude sonnet
claimed_at: "2026-12-05T01:31:32Z"
evidence: gate passed 2026-12-05 (driver-verified)
---

# Write the walkthrough: from a regulation to working code, in seven pages

The teaching documents of the project. Each page follows one thread from the regulation, through the specification, the data, the code and the test, to the screen. On the first attempt a script copies the batch drafts into place. If you are an agent, the drafts did not pass the check or did not exist: check every path, name and quotation in them against the repository.

## Read first

- `plans/los-poc/waves/docs-instructions.md`: the outline of each page and the rules of style.
- `scripts/check_docs.py` (the docstring).
- `AGENTS.md`: the rule on Simplified Technical English.

## Change

- The pages: `01-fact-pattern`: one fact from the form to the `fact` table, a change, the history, the view; `02-one-rule-ar03`: the Regulation Z coverage rule from the regulation text to the table in the specification, the function, its tests, the determination row and the screen; `03-a-deadline-dl01`: the Loan Estimate deadline: the event, the calendar, the data row, the engine, acceptance test AT-01; `04-a-gate-g05`: the consummation gate and its blockers; `05-a-notice-n01`: the notice of action from the decision record to the stored text; `06-restricted-data`: monitoring information: why it is apart and how the code keeps it apart; `07-a-change-in-the-law`: what to change when a threshold or a rule changes: a parameter row, a rule version, a specification issue, the gist.
- Each page: the title as the first line; a first paragraph that says what the reader will be able to do; the thread in numbered steps; for each step the specification ID and an excerpt of the real code or data: a line that starts with `Source:` and gives the path in backticks, an empty line, then a fenced code block with 5 to 25 lines copied exactly from that file, in one piece; a last section `## Exercise` (`Change X and predict which test fails`). A page has three or more excerpts.
- `docs/walkthrough/README.md`: the order of the pages and what a reader needs first (`README.md` of the repository).
- `python3 scripts/check_docs.py walkthrough` proves that each page exists, that each path that a page names in backticks exists, and that each code block that is marked with a source path is a real excerpt of that file. Make it pass; do not edit the script.
- Simplified Technical English. No sales language. Say what the proof of concept does not do where a reader could think it does.

## Do not change

- All code. `scripts/check_docs.py`.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- A reader who follows page 02 can find each file and sees the same lines.
- The gate passes.

## Record

Gate: `python3 scripts/check_docs.py walkthrough && python3 scripts/check_context.py`. Result: 0 problems; all context checks ok. Date: 2026-12-04. The pages were restored from the tag `keep/g04-walkthrough`.

## Resume notes

Reopened by the orchestrator on 2026-12-04. Your diagnosis was right: the draft `plans/los-poc/drafts/docs/page-readme/` had links that resolve only in `docs/walkthrough/`. The orchestrator removed that draft on the plan branch; the controls pass there now. Your work is on the tag `keep/g04-walkthrough`. Restore it: `git checkout keep/g04-walkthrough -- docs/walkthrough` (only the paths in `touches`), then run the gate.

# Walkthrough: from a regulation to working code

This walkthrough shows how a sentence in a regulation becomes data, code, a test and a screen in this proof of concept. It has seven pages. Each page follows one thread from start to end. After the seven pages, you can find the code for a specification ID, read the test that proves it, and predict what changes when the law changes.

## Who this is for

The reader is a developer or an analyst. You do not need to know loan origination. You must read Python and simple SQL.

Keep the repository open while you read. Each page names files by their path from the repository root. Each page also has excerpts. An excerpt is an exact copy of lines in the file that it names. Open the file and find the same lines.

## Read first

1. `README.md`: what the product is and how to start it.
2. `AGENTS.md`: the layout of the repository and the rule that the product works with no screens.
3. `docs/spec/regulation-driven-loan-origination-requirements.md`: the specification. Do not read all of it. Read Part II, sections 0.1 to 0.4 (the marks, the obligation classes, the types and the fact pattern). The pages tell you which other sections to read.

The specification uses three marks:

- **[V]**: checked against the regulation text.
- **[U]**: not checked. Validate it before you rely on it.
- **[P]**: the regulation leaves the value to the institution. The value is an institution parameter.

The pages keep these marks. A working assumption of the project is not law. No lawyer reviewed the specification or the code. Nothing here is legal advice.

## The pages, in order

Read the pages in this order. Each page uses terms from the pages before it.

1. [`docs/walkthrough/01-fact-pattern.md`](01-fact-pattern.md): one fact goes from a form to the `fact` table, then changes, keeps its history and shows in a view.
2. [`docs/walkthrough/02-one-rule-ar03.md`](02-one-rule-ar03.md): the Regulation Z coverage rule (AR-03) goes from the regulation text to a function, its tests, a determination row and a screen.
3. [`docs/walkthrough/03-a-deadline-dl01.md`](03-a-deadline-dl01.md): the Loan Estimate deadline (DL-01) comes from an event, a calendar, a data row and the deadline engine, and acceptance test AT-01 proves it.
4. [`docs/walkthrough/04-a-gate-g05.md`](04-a-gate-g05.md): the consummation gate (G-05) stops a loan and lists each blocker with its specification ID.
5. [`docs/walkthrough/05-a-notice-n01.md`](05-a-notice-n01.md): the notice of action taken (N-01) goes from the decision record to stored text that never changes.
6. [`docs/walkthrough/06-restricted-data.md`](06-restricted-data.md): monitoring information is kept apart, and the code refuses and logs each read by a role that may not read it.
7. [`docs/walkthrough/07-a-change-in-the-law.md`](07-a-change-in-the-law.md): when a threshold or a rule changes, you change a parameter row, a rule version or a specification issue, and the operator copies the specification to the gist.

## How to use a page

Each page has the same form:

- A first paragraph says what you can do after the page.
- **The thread** gives numbered steps. Each step names a specification ID, says what happens and why, and gives an excerpt.
- **What the proof of concept does not do** gives the limits of the thread.
- **Exercise** gives one small change. You predict a result, then you make the change and check the result.

Run the tests through `scripts/dev.py`, as `AGENTS.md` says. Do not call `pytest` or `uv` directly. After an exercise, undo your change.

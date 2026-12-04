---
id: d04-web-compliance-panels
status: pending
depends_on: [d03-web-application, c17-services-review, c06-deadlines-conditions]
touches:
  - src/los/web/routes/compliance.py
  - src/los/web/routes/notices.py
  - src/los/web/templates/compliance/*
  - src/los/web/templates/notices/*
  - src/los/web/templates/applications/panels/20_determinations.html
  - src/los/web/templates/applications/panels/30_deadlines.html
  - src/los/web/static/compliance.css
  - tests/web/test_compliance.py
  - tests/web/test_notices.py
  - docs/spec/issues/d04-web-compliance-panels-*.md
lane: none
gate: python3 scripts/dev.py test tests/web/test_compliance.py tests/web/test_notices.py && python3 scripts/dev.py check
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Write the compliance panels: determinations, deadlines, events, notices

These panels show what the regulations decided about an application and why: each rule outcome with its reasons and inputs, each legal deadline with its clock, each notice with its stored text.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II sections 3.9, 5, 6.2, 7 and 8.
- `plans/los-poc/architecture.md`: sections 12 and 13.
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- Follow architecture section 13: pages rendered on the server, plain HTML forms, post then redirect, no JavaScript framework and no build step. A route calls services and process functions; it holds no rule and no SQL.
- Panel `20_determinations.html` on the application overview: one row for each current determination: the rule, the subject, the outcome as a badge (`indeterminate` is marked as a blocker), the rationale, the citations. A link to `GET /applications/{id}/determinations/{determination_id}`: the details, the facts that the rule read (each links to its history), the parameter versions, the earlier outcomes, the older versions of the same determination, and the override record.
- Overrides: `POST` to request an override (outcome, reason) and to approve it. The approver must be another user (the service refuses; show the message). An overridden outcome shows both: the rule outcome and the override.
- A button `Run the rules again` (calls `run_rules`).
- Panel `30_deadlines.html`: the legal deadlines (class M) in one table and the internal warnings (class O) in a second table with the heading `Internal warnings (not legal deadlines)`; due date, status, the trigger event, the calendar and the citation of the rule row; the earliest consummation date with the rows that produce it; the conditions before closing with their state.
- `GET /applications/{id}/events`: the event log, newest first, with both times and the actor. `GET /applications/{id}/tasks` with a close button.
- `src/los/web/routes/notices.py`: `GET /applications/{id}/notices` (each notice that applies now, from the open deadline rows and determinations, with a `Preview` and a `Send` form: recipient, method), `POST` to send through the functions of `services.disclosures` and `services.decision`, `GET /communications/{id}` (the stored text, exactly as sent, in a `<pre>` block, with the data snapshot), `POST` to record a receipt. A refusal (no e-consent, a gate) shows its message.
- Use the classes of `src/los/web/static/los.css`. For a class that the area needs and the file lacks, add `src/los/web/static/<area>.css` and load it in the block `extra_css` of `base.html`.
- Tests: the panels of a seeded application show AR-01 and AR-03 with outcomes; the detail page lists a fact that links to a history page; an override by the same user is refused and by a second user works; class O rows are in the second table and never in the first; send N-03 and read the stored text; record a receipt.

## Do not change

- `src/los/web/app.py`, `base.html` and `los.css` (unless this step owns them).
- Everything outside `src/los/web/` and `tests/web/`.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- An internal warning is never shown as a legal deadline (specification DL-R1).
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes).

## Resume notes

(none)

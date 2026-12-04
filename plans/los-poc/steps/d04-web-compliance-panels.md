---
id: d04-web-compliance-panels
status: done
depends_on: [d03-web-application, h04-api-compliance]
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
  - src/los/operations/extra_d04.py
  - tests/api/test_extra_d04.py
  - docs/spec/issues/d04-web-compliance-panels-*.md
lane: none
gate: python3 scripts/dev.py test tests/web/test_compliance.py tests/web/test_notices.py && python3 scripts/dev.py check && python3 scripts/check_api_parity.py
claimed_by: claude sonnet
claimed_at: "2026-12-04T19:47:25Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Write the compliance panels: determinations, deadlines, events, notices

These panels show what the regulations decided about an application and why: each rule outcome with its reasons and inputs, each legal deadline with its clock, each notice with its stored text.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II sections 3.9, 5, 6.2, 7 and 8.
- The step files `plans/los-poc/steps/h04-api-compliance.md`: the operations that this step calls. Their `Record` sections give the shape of each result. `python3 scripts/dev.py los api list` prints all operations.
- `plans/los-poc/architecture.md`: sections 12 and 13.
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- Follow architecture section 13.3: pages rendered on the server, plain HTML forms, post then redirect, no JavaScript framework and no build step. A route reaches the product only through operations: `operate(request, "area.verb", path=..., query=..., body=...)`, with the name as plain text. A module in `src/los/web/` imports from the package `los` only `los.operations`, `los.api` and `los.web`; `python3 scripts/check_api_parity.py` is in the gate and refuses any other import.
- A panel gets its data from a function of this step: export `PANELS = {"20_determinations.html": ..., "30_deadlines.html": ...}` in `compliance.py`, each a function `(request, application_id) -> dict` that calls the operations. The overview of step d03 finds the dict and gives the result to the template as `panel`.
- Panel `20_determinations.html` on the application overview (`determinations.list`): one row for each current determination: the rule, the subject, the outcome as a badge (`indeterminate` is marked as a blocker), the rationale, the citations. A link to `GET /applications/{id}/determinations/{determination_id}` (`determinations.get`): the details, the facts that the rule read (each links to its history), the parameter versions, the earlier outcomes, the older versions of the same determination, and the override record.
- Overrides: `POST` to request an override (`determinations.request_override`) and to approve it (`determinations.approve_override`). The approver must be another user (the operation refuses; show the message). An overridden outcome shows both: the rule outcome and the override.
- A button `Run the rules again` (`determinations.run`).
- Panel `30_deadlines.html` (`deadlines.list`): the legal deadlines (class M) in one table and the internal warnings (class O) in a second table with the heading `Internal warnings (not legal deadlines)`; due date, status, the trigger event, the calendar and the citation of the rule row; the earliest consummation date with the rows that produce it; the conditions before closing with their state.
- `GET /applications/{id}/events` (`events.list`): the event log, newest first, with both times and the actor. `GET /applications/{id}/tasks` (`tasks.list`) with a close button (`tasks.close`). A form to charge a fee (`fees.charge`); when gate G-01 blocks, show the blockers.
- `src/los/web/routes/notices.py`: `GET /applications/{id}/notices` (`notices.applicable`: each notice that applies now, with a `Preview` (`notices.preview`) and a `Send` form: recipient, method), `POST` to send (`notices.send`), `GET /communications/{id}` (`notices.communication`: the stored text, exactly as sent, in a `<pre>` block, with the data snapshot), `POST` to record a receipt (`notices.record_receipt`). A refusal (no e-consent, a gate) shows its message.
- Use the classes of `src/los/web/static/los.css`. For a class that the area needs and the file lacks, add `src/los/web/static/<area>.css` and load it in the block `extra_css` of `base.html`.
- Tests: the panels of a seeded application show AR-01 and AR-03 with outcomes; the detail page lists a fact that links to a history page; an override by the same user is refused and by a second user works; class O rows are in the second table and never in the first; send N-03 and read the stored text; record a receipt; an appraisal fee that G-01 blocks shows the blocker.
- When an outcome is not `ok`, show the same page with `error.message`, each message of `error.fields` at its field, and `error.blockers` as a list with the specification ID of each blocker. Never show a stack trace.
- If a page needs data or an act that no operation gives, do not go around the rule. Add the operation in `src/los/operations/extra_d04.py` (thin, as architecture section 13.1 says) with an API test in `tests/api/test_extra_d04.py` that carries `pytest.mark.operation(...)`, and name it in the record. If the function below the operation is absent too, stop as blocked and say which one.

## Do not change

- `src/los/web/app.py`, `base.html` and `los.css` (unless this step owns them).
- Everything outside `src/los/web/` and `tests/web/`, except the two `extra` files of this step.
- `scripts/check_api_parity.py`.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- An internal warning is never shown as a legal deadline (specification DL-R1).
- The gate passes.

## Record

Gate: the `gate` command of this file. Result on 2026-12-04: 11 step tests pass, `dev.py check` passes (1484 tests), `check_api_parity.py` reports 0 problems.

Decisions for later steps:

- `compliance.py` exports `PANELS` (`20_determinations.html`, `30_deadlines.html`). The determinations panel links to the pages for events, tasks, notices and fees.
- Routes: `/applications/{id}/determinations` (list, `run`), `.../determinations/{did}` (detail), `.../override`, `.../overrides/{oid}/approve`, `/applications/{id}/events`, `/tasks`, `/tasks/{tid}/close`, `/fees`; in `notices.py`: `/applications/{id}/notices`, `.../notices/{nid}/preview`, `.../send`, `/communications/{cid}`, `.../receipt`.
- A refused act shows the same page with the status and `error` (message, fields, blockers). No new operation was needed: `extra_d04.py` is not created.
- The panels use only classes of `los.css`. Pages of this step load `compliance.css`.

## Resume notes

(none)

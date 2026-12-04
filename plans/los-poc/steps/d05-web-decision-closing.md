---
id: d05-web-decision-closing
status: pending
depends_on: [d03-web-application, c13-closing, c17-services-review]
touches:
  - src/los/web/routes/decision.py
  - src/los/web/routes/closing.py
  - src/los/web/templates/decision/*
  - src/los/web/templates/closing/*
  - src/los/web/templates/applications/panels/40_decision.html
  - src/los/web/templates/applications/panels/50_closing.html
  - src/los/web/static/decision.css
  - tests/web/test_decision.py
  - tests/web/test_closing.py
  - docs/spec/issues/d05-web-decision-closing-*.md
lane: none
gate: python3 scripts/dev.py test tests/web/test_decision.py tests/web/test_closing.py && python3 scripts/dev.py check
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Write the screens for the decision, credit review, closing, disbursement and booking

The screens where a gate can say no. Each one shows the blockers of its gate with the specification ID behind each blocker, before the user tries the act.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II sections 3.11, 6.1, 7.3, 10 and test AT-22.
- `plans/los-poc/architecture.md`: sections 12 and 13.
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- Follow architecture section 13: pages rendered on the server, plain HTML forms, post then redirect, no JavaScript framework and no build step. A route calls services and process functions; it holds no rule and no SQL.
- `GET /applications/{id}/decision` (roles `underwriter`, `approver`): the result of gate G-03 as a list of blockers; the underwriting standard results with a row to add an exception; the form for the decision (decision, risk rating, ranked reasons from the code set `DenialReason` as selects, never free text; counteroffer terms). `POST` calls `services.decision.decide`. A `ControlError` (authority, separation of duties) shows its message and a form to record a compensating control (another user must approve it).
- This screen and its templates must not show monitoring information and must not call `los.monitoring.read`. Show one line: `Monitoring information is held apart from the credit file.`
- After a decision: the notice of action with gate G-04 (a reviewer other than the decider confirms the reasons), send, record the receipt; counteroffer accept or reject; commitment accepted or not.
- Credit review: record a request with its receipt date (the screen says `timely` or `out of time` from the service result), schedule the committee, record the committee decision.
- `GET /applications/{id}/closing` (role `closer`): the blockers of gate G-05 in groups (determinations, waiting periods, disclosures, flood, stock, evidence, terms); the form for the executed terms beside the approved terms, with differences marked; the consummation form.
- Disbursement (roles `funding_authorizer`, `funding_releaser`): authorize, change payee, release, with the blockers of G-06. Booking: the booked terms and classification form with the blockers of G-07; after booking a link to the origination snapshot as formatted JSON.
- Panels `40_decision.html` and `50_closing.html` on the overview: a summary and the link to each screen, shown only in the states where they apply.
- Use the classes of `src/los/web/static/los.css`. For a class that the area needs and the file lacks, add `src/los/web/static/<area>.css` and load it in the block `extra_css` of `base.html`.
- Tests: an underwriter sees the G-03 blockers of a seeded application; a decision by a user without authority shows the message and records nothing; the decision page of an application that has monitoring information does not contain any of its values (seed the values through `los.monitoring.record`, then search the page text); one user can not authorize and release the same disbursement; a booked rate that differs shows the difference and blocks.

## Do not change

- `src/los/web/app.py`, `base.html` and `los.css` (unless this step owns them).
- Everything outside `src/los/web/` and `tests/web/`.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- No page of this step shows a value of the restricted store.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes).

## Resume notes

(none)

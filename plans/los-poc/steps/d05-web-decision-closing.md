---
id: d05-web-decision-closing
status: done
depends_on: [d03-web-application, h05-api-decision, h06-api-closing]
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
  - src/los/operations/extra_d05.py
  - tests/api/test_extra_d05.py
  - docs/spec/issues/d05-web-decision-closing-*.md
lane: none
gate: python3 scripts/dev.py test tests/web/test_decision.py tests/web/test_closing.py && python3 scripts/dev.py check && python3 scripts/check_api_parity.py
claimed_by: claude sonnet
claimed_at: "2026-12-04T20:28:04Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Write the screens for the decision, credit review, closing, disbursement and booking

The screens where a gate can say no. Each one shows the blockers of its gate with the specification ID behind each blocker, before the user tries the act.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II sections 3.11, 6.1, 7.3, 10 and test AT-22.
- The step files `plans/los-poc/steps/h05-api-decision.md`, `plans/los-poc/steps/h06-api-closing.md`: the operations that this step calls. Their `Record` sections give the shape of each result. `python3 scripts/dev.py los api list` prints all operations.
- `plans/los-poc/architecture.md`: sections 12 and 13.
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- Follow architecture section 13.3: pages rendered on the server, plain HTML forms, post then redirect, no JavaScript framework and no build step. A route reaches the product only through operations: `operate(request, "area.verb", path=..., query=..., body=...)`, with the name as plain text. A module in `src/los/web/` imports from the package `los` only `los.operations`, `los.api` and `los.web`; `python3 scripts/check_api_parity.py` is in the gate and refuses any other import.
- `GET /applications/{id}/decision` (roles `underwriter`, `approver`): the result of gate G-03 as a list of blockers (`gates.check`); the underwriting standard results with a row to add an exception (`underwriting.get`, `underwriting.add_exception`); the form for the decision (decision, risk rating, ranked reasons from the code set `DenialReason` as selects, never free text; counteroffer terms). `POST` calls `decisions.record`. A `control` error (authority, separation of duties) shows its message and a form to record a compensating control (`decisions.record_compensating_control`; another user approves it with `decisions.approve_compensating_control`).
- This screen and its templates must not show monitoring information and must not call an operation of the area `monitoring`. Show one line: `Monitoring information is held apart from the credit file.`
- After a decision: the notice of action with gate G-04 (a reviewer other than the decider confirms the reasons: `decisions.confirm_reasons`), send (`decisions.send_notice`), record the receipt (`decisions.record_notice_receipt`); counteroffer accept or reject; commitment accepted or not.
- Credit review: record a request with its receipt date (`reviews.request`; the screen says `timely` or `out of time` from the result), schedule the committee, the independent evaluation acts, record the committee decision (the other `reviews` operations).
- `GET /applications/{id}/closing` (role `closer`; `closing.get`): the blockers of gate G-05 in groups (determinations, waiting periods, disclosures, flood, stock, evidence, terms); the form for the executed terms beside the approved terms, with differences marked (`closing.record_executed_terms`); the consummation form (`closing.consummate`).
- Disbursement (roles `funding_authorizer`, `funding_releaser`): authorize, change payee, release (the `disbursements` operations), with the blockers of G-06. Booking: the booked terms and classification form (`loans.book`) with the blockers of G-07; after booking a link to the origination snapshot as formatted JSON (`loans.snapshot`).
- Panels `40_decision.html` and `50_closing.html` on the overview: a summary and the link to each screen, shown only in the states where they apply. Export a dict `PANELS` in `decision.py` and in `closing.py` (file name to a function `(request, application_id) -> dict`), as the overview of step d03 expects.
- Use the classes of `src/los/web/static/los.css`. For a class that the area needs and the file lacks, add `src/los/web/static/<area>.css` and load it in the block `extra_css` of `base.html`.
- Tests: an underwriter sees the G-03 blockers of a seeded application; a decision by a user without authority shows the message and records nothing; the decision page of an application that has monitoring information does not contain any of its values (record the values with the operation `monitoring.record` as a compliance user, through the API route of the same test client, then search the page text); one user can not authorize and release the same disbursement; a booked rate that differs shows the difference and blocks.
- When an outcome is not `ok`, show the same page with `error.message`, each message of `error.fields` at its field, and `error.blockers` as a list with the specification ID of each blocker. Never show a stack trace.
- If a page needs data or an act that no operation gives, do not go around the rule. Add the operation in `src/los/operations/extra_d05.py` (thin, as architecture section 13.1 says) with an API test in `tests/api/test_extra_d05.py` that carries `pytest.mark.operation(...)`, and name it in the record. If the function below the operation is absent too, stop as blocked and say which one.

## Do not change

- `src/los/web/app.py`, `base.html` and `los.css` (unless this step owns them).
- Everything outside `src/los/web/` and `tests/web/`, except the two `extra` files of this step.
- `scripts/check_api_parity.py`.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- No page of this step shows a value of the restricted store.
- The gate passes.

## Record

Gate: `python3 scripts/dev.py test tests/web/test_decision.py tests/web/test_closing.py && python3 scripts/dev.py check && python3 scripts/check_api_parity.py`. Result: 12 step tests pass, 1583 tests pass in `check`, parity has 0 problems. Date: 2026-12-04.

- No new operation was needed. `extra_d05.py` was not made.
- `src/los/web/routes/decision.py`: `PANELS = {"40_decision.html": ...}`. Pages: `GET/POST /applications/{id}/decision` (roles underwriter, approver), plus POST acts below it (`/underwriting/exceptions`, `/decision/compensating-control`, `/decision/confirm-reasons`, `/decision/send-notice`, `/decision/notice-receipt`, counteroffer and commitment answers, `/review/...`).
- `src/los/web/routes/closing.py`: `PANELS = {"50_closing.html": ...}`. Pages: `/applications/{id}/closing` (closer), `/disbursements` (funding roles), `/booking` (any user), `/loans/{loan_id}/snapshot`.
- Shared macros: `templates/decision/macros.html` (`blockers`, `reason_selects`).
- The booking page marks fields that differ from the executed terms and shows the G-07 blockers with their IDs.

## Resume notes

(none)

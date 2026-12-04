---
id: d03-web-application
status: pending
depends_on: [d02-web-forms]
touches:
  - src/los/web/routes/applications.py
  - src/los/web/templates/applications/*
  - src/los/web/static/applications.css
  - tests/web/test_applications.py
  - docs/spec/issues/d03-web-application-*.md
lane: none
gate: python3 scripts/dev.py test tests/web/test_applications.py && python3 scripts/dev.py check
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Write the application screens: intake, parties, credit requests, collateral, pricing

The working screens of a loan officer: take an application, add the parties, the credit requests with their purposes, the collateral and the pricing.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II sections 2 and 3.1 to 3.7.
- `plans/los-poc/architecture.md`: sections 12 and 13.
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- Follow architecture section 13: pages rendered on the server, plain HTML forms, post then redirect, no JavaScript framework and no build step. A route calls services and process functions; it holds no rule and no SQL.
- `src/los/web/routes/applications.py` with `NAV = [("Applications", "/applications", ())]`: `GET /applications` (the list with status, principal applicant, amount, next legal deadline); `GET /applications/new` and `POST` (`create_application`); `GET /applications/{id}` (the overview: status and the transitions that are allowed now, parties, credit requests, collateral, the open tasks; a place where later steps add panels: include each template that exists in `templates/applications/panels/` in name order, with the application in the context); forms to add a party (new or existing), a credit request with one or more purpose rows, a collateral with its link, a structure, a financial statement with income lines, a credit report, pricing terms and fees; buttons for intent to proceed, incomplete, complete and withdraw. Each POST calls one service function.
- Use the catalog forms of step d02 for every entity form. Do not write a field by hand.
- The overview shows each credit request as a card: amount, form, the purpose rows with their classes, the collateral with lien position, the pricing with APR or EIR when they exist.
- On a `FactError`, `ControlError` or `WorkflowError`, show the same page with the message. Never show a stack trace.
- Use the classes of `src/los/web/static/los.css`. For a class that the area needs and the file lacks, add `src/los/web/static/<area>.css` and load it in the block `extra_css` of `base.html`.
- Tests: create an application from the browser and reach `underwriting`; the purpose rows that do not sum to the amount give a message; the overview of a seeded application shows its parties and requests; a transition that the diagram does not allow has no button.

## Do not change

- `src/los/web/app.py`, `base.html` and `los.css` (unless this step owns them).
- Everything outside `src/los/web/` and `tests/web/`.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- The path of scenario `s01-rural-home` can be entered from an empty application with the browser alone.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes).

## Resume notes

(none)

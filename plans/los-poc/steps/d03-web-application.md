---
id: d03-web-application
status: pending
depends_on: [d02-web-forms, h03-api-applications]
touches:
  - src/los/web/routes/applications.py
  - src/los/web/templates/applications/*
  - src/los/web/static/applications.css
  - tests/web/test_applications.py
  - src/los/operations/extra_d03.py
  - tests/api/test_extra_d03.py
  - docs/spec/issues/d03-web-application-*.md
lane: none
gate: python3 scripts/dev.py test tests/web/test_applications.py && python3 scripts/dev.py check && python3 scripts/check_api_parity.py
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Write the application screens: intake, parties, credit requests, collateral, pricing

The working screens of a loan officer: take an application, add the parties, the credit requests with their purposes, the collateral and the pricing.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II sections 2 and 3.1 to 3.7.
- The step files `plans/los-poc/steps/h03-api-applications.md`: the operations that this step calls. Their `Record` sections give the shape of each result. `python3 scripts/dev.py los api list` prints all operations.
- `plans/los-poc/architecture.md`: sections 12 and 13.
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- Follow architecture section 13.3: pages rendered on the server, plain HTML forms, post then redirect, no JavaScript framework and no build step. A route reaches the product only through operations: `operate(request, "area.verb", path=..., query=..., body=...)`, with the name as plain text. A module in `src/los/web/` imports from the package `los` only `los.operations`, `los.api` and `los.web`; `python3 scripts/check_api_parity.py` is in the gate and refuses any other import.
- `src/los/web/routes/applications.py` with `NAV = [("Applications", "/applications", ())]`: `GET /applications` (`applications.list`: the work list with status, principal applicant, amount, next legal deadline, open tasks); `GET /applications/new` and `POST` (`applications.create`); `GET /applications/{id}` (`applications.get`: the overview: status and the transitions that are allowed now, parties, credit requests, collateral, the open tasks; a place where later steps add panels: each route module of `los.web.routes` can export a dict `PANELS` from a template file name to a function `(request, application_id) -> dict`; the overview calls each function, and includes the template `applications/panels/<file name>` with the result as `panel`, in the order of the file names); forms to add a party (new, or existing through `parties.search`), a credit request with one or more purpose rows, a collateral with its link, a structure, a financial statement with income lines, a credit report (`applications.add_child`), pricing terms (`applications.price`), the valuation acts (`valuations.order`, `valuations.complete`, `valuations.rely_on`); buttons for intent to proceed, incomplete, items supplied, complete and withdraw. Each POST calls one operation.
- Use the catalog forms of step d02 for every entity form. Do not write a field by hand.
- The overview shows each credit request as a card: amount, form, the purpose rows with their classes, the collateral with lien position, the pricing with APR or EIR when they exist.
- Show a button only for a transition in `allowed_transitions` of `applications.get`.
- Use the classes of `src/los/web/static/los.css`. For a class that the area needs and the file lacks, add `src/los/web/static/<area>.css` and load it in the block `extra_css` of `base.html`.
- Tests: create an application from the browser and reach `underwriting`; the purpose rows that do not sum to the amount give a message; the overview of a seeded application shows its parties and requests; a transition that the diagram does not allow has no button.
- When an outcome is not `ok`, show the same page with `error.message`, each message of `error.fields` at its field, and `error.blockers` as a list with the specification ID of each blocker. Never show a stack trace.
- If a page needs data or an act that no operation gives, do not go around the rule. Add the operation in `src/los/operations/extra_d03.py` (thin, as architecture section 13.1 says) with an API test in `tests/api/test_extra_d03.py` that carries `pytest.mark.operation(...)`, and name it in the record. If the function below the operation is absent too, stop as blocked and say which one.

## Do not change

- `src/los/web/app.py`, `base.html` and `los.css` (unless this step owns them).
- Everything outside `src/los/web/` and `tests/web/`, except the two `extra` files of this step.
- `scripts/check_api_parity.py`.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- The path of scenario `s01-rural-home` can be entered from an empty application with the browser alone.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes).

## Resume notes

(none)

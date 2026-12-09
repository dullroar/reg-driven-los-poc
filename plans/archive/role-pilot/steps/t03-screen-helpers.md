---
id: t03-screen-helpers
status: done
depends_on: [c02-operation-roles]
touches:
  - src/los/web/deps.py
  - src/los/web/forms.py
  - src/los/web/app.py
  - src/los/web/templates/base.html
  - src/los/web/static/los.css
  - src/los/operations/names.py
  - tests/api/test_names.py
  - tests/web/screen_text.py
  - tests/web/test_screen_helpers.py
  - tests/web/test_shell.py
  - tests/web/test_forms.py
  - data/reference/system_tables.d/t03-screen-helpers.csv
  - tests/api/operation_roles.d/t03-screen-helpers.csv
lane: none
gate: python3 scripts/dev.py test tests/web tests/api && python3 scripts/check_api_parity.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-07T21:39:55Z"
evidence: gate passed 2026-12-07 (driver-verified)
---
# Add the shared screen helpers: labels, formats, names, allowed acts, clear errors and the text test

## The findings (F-07, F-11, F-13, F-15)

Read `plans/archive/role-pilot/reference/findings.md`, rows F-07, F-11, F-13 and F-15. The screens show codes, IDs and Python values. They show acts that the role cannot do. An error is technical and shows two times. The navigation is in the order of the alphabet.

This step makes the shared tools. Steps `t04` to `t08` use them on the screens of each area.

## Read first

- `plans/archive/role-pilot/reference/screen-standard.md`, parts 3, 4 and 5.
- `src/los/web/deps.py` (`render`, `navigation`, `operate`, `error_context`), `src/los/web/app.py` (`_collect_nav`), `src/los/web/forms.py` (near the place that puts `entity.attribute:` before a message), `src/los/web/templates/base.html`.
- `src/los/operations/catalog.py` (`catalog.code_set`), `src/los/operations/users.py`, `src/los/operations/system.py` (`system.operations`, `system.roles`).
- `scripts/check_api_parity.py`, the rules for `src/los/web/`: a screen module calls operations and imports nothing else from the product.

## Change

- Write the tests first.
- **A new operation `names.resolve`** (`GET /names`, each role, query `refs`): for a list of references such as `party:<id>`, `collateral:<id>`, `credit_request:<id>`, `application:<id>`, `loan:<id>`, `user:<id>`, it gives a short text for a person, as part 3 of the standard says. An ID that does not exist gives "Not found". Put the logic in a service function. The appraiser gets a name only for a thing of the appraiser desk.
- **Jinja filters and helpers in `deps.py`**, each one through operations: `label(code_set, code)`, `role_label`, `user_name`, `name(reference)`, `money`, `rate`, `date`, `datetime`, `yes_no`, `or_not_recorded`, `class_label` (the obligation class in words), `spec_ref` (the name and the ID of a specification ID as a link to its trace page). Read each code set and each name one time for a request.
- **A helper `can(operation_name)`** for templates: true when a role of the user is in the roles of the operation. Read the roles from `system.operations`. A template uses it to show or to hide an act.
- **A macro for the compliance marks** (part 5 of the standard): the shape as inline SVG, the colour and the text. Add the styles to `los.css`.
- **The header and the navigation.** Show the role label, not the code. Put "Home" first, then the entries in an order that each route module gives with its `NAV` entry (add an optional number; the default keeps the order of today). The header must not break into two lines at a width of 1200 pixels for a user with five entries.
- **Errors.** One error shows one time. A field error names the field by its label and says what to do: "Channel: select a value." Change the place in `forms.py` that makes the technical text. A blocker of a gate shows one sentence, the name of the rule and the citation. It does not show the code of the blocker.
- **The error page.** Error 403 says which roles can open the page.
- **The text test helper** `tests/web/screen_text.py`: a function that takes the HTML of a page and returns the problems: a token in `snake_case` in the visible text, a 32-character ID in the visible text, the words `None`, `True` or `False`, a timestamp with seconds, a money amount with no separator of thousands, a `do_not_use` word of `data/reference/terms.csv`. Text in an element with the attribute `data-raw` is not checked (for the pages that show the specification, the operations and the trace). Write tests of the helper on small samples.

## Do not change

- The templates of the areas (steps `t04` to `t08`). Files outside `touches`. The `gate` command.

## Done when

- The tests prove each filter, `can`, the navigation order, one clear error for the empty channel, and the text test helper.
- The gate passes.

## Record

Date: 2026-12-07. Gate: `python3 scripts/dev.py test tests/web tests/api && python3 scripts/check_api_parity.py && python3 scripts/dev.py check`. Result: passed (451 web and API tests, 0 parity problems, lint clean, 2173 tests in all).

Header check: a temporary browser test (not kept) measured the header at a width of 1200 pixels. It was one line with four and with five entries. With five entries, the end of the institution name and of the user text was cut.

What steps `t04` to `t08` use:

- Filters: `x | label("<code set>")`, `role_label`, `user_name`, `name` (for example `("party:" ~ id) | name`), `money`, `rate`, `date`, `datetime`, `yes_no`, `or_not_recorded`, `class_label`, `spec_ref`. They work also in an imported macro.
- Globals: `can("<operation>")` and `compliance_mark("<mark>")`. `can` does not read the status of the application. An unknown operation name is an error.
- `names.resolve` (`GET /names?refs=kind:id,...`). Kinds: `application`, `collateral`, `credit_request`, `loan`, `party`, `user`, `valuation`, `spec`.
- Text test: `screen_problems(html)` in `tests/web/screen_text.py`. Put `data-raw` on an element that shows the specification, the operations or the trace.
- A `NAV` entry can be `(label, path, roles, text, number)`. The default number is 100. "Home" is always first.
- A page that gives `groups`, or `fields` and `entity`, to `render` gets plain field messages. `error.field_messages` holds the messages that no field shows.

Decisions:

- The logic of `names.resolve` is in functions of `src/los/operations/names.py`, because `src/los/services/` is not in `touches`.
- The citation of a blocker comes from the deadline rules, the notices or the regimes. A gate such as G-01 has no citation in these files. Then the blocker shows only the text and the name of the rule.
- The words for the obligation classes in `forms.py` are now those of the screen standard.
- The decision, closing and disbursement templates still show blocker codes. Steps `t05` and `t06` change them. This step changed only the shared error block.

Open point for step `c07-appraiser-desk`:

- The registry still refuses `names.resolve` to a user with only the role appraiser (403). To open it, add `"names.resolve"` to `APPRAISER_READS` in `src/los/operations/registry.py`. That file is not in `touches` of this step or of `c07`. The orchestrator must add it to `touches` of `c07`.
- The operation already limits the appraiser: users, requirements, and a collateral or a valuation of an order to the party of the appraiser. A test in `tests/api/test_names.py` proves it.

## Resume notes

(none)

---
id: d02-web-forms
status: pending
depends_on: [d01-web-shell, h02-api-facts]
touches:
  - src/los/web/forms.py
  - src/los/web/markdown.py
  - src/los/web/routes/facts.py
  - src/los/web/templates/forms/*
  - src/los/web/templates/facts/*
  - src/los/web/static/forms.css
  - tests/web/test_forms.py
  - tests/web/test_markdown.py
  - src/los/operations/extra_d02.py
  - tests/api/test_extra_d02.py
  - docs/spec/issues/d02-web-forms-*.md
lane: none
gate: python3 scripts/dev.py test tests/web/test_forms.py tests/web/test_markdown.py && python3 scripts/dev.py check && python3 scripts/check_api_parity.py
claimed_by: ""
claimed_at: ""
evidence: "gate passed 2026-12-04: 23 new tests, 1227 in all, parity 0 problems"
---

# Write the forms that the catalog drives, the fact history and the page that says why a field exists

The central idea of the project on one screen: a field is on the form because a row of the specification puts it there. The form is built from the answer of the operation `catalog.entity`, and each field links to the requirement behind it and to the history of its value.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II sections 0.2, 0.3 and 0.4.
- `plans/los-poc/architecture.md`: sections 5, 7 and 8.
- The step files `plans/los-poc/steps/h02-api-facts.md`: the operations that this step calls. Their `Record` sections give the shape of each result. `python3 scripts/dev.py los api list` prints all operations.
- `plans/los-poc/architecture.md`: sections 12 and 13.
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- Follow architecture section 13.3: pages rendered on the server, plain HTML forms, post then redirect, no JavaScript framework and no build step. A route reaches the product only through operations: `operate(request, "area.verb", path=..., query=..., body=...)`, with the name as plain text. A module in `src/los/web/` imports from the package `los` only `los.operations`, `los.api` and `los.web`; `python3 scripts/check_api_parity.py` is in the gate and refuses any other import.
- `src/los/web/forms.py`: `fields_for(entity_description, current_facts, only=None) -> list[Field]`, where `entity_description` is the result of `catalog.entity` and `current_facts` is the result of `facts.get` (label, input kind from the type, the options of the code set, the current value as text, the class M/E/D/O, the requirement IDs, the provenance of the current fact). Input kinds: text; number with the right step for `Money`, `Rate`, `Ratio`, `Int`; date; a three-way choice `Y` / `N` / `Unknown` for `Tri` (never a check box, because `Unknown` is a value); a check box for `Bool`; a select for `Code`; a text area with JSON for `Record`. A class D field is shown and can not be edited. `form_values(form) -> dict` takes the posted fields as text (an empty field means no change). The screen does not decode a value: the operation `facts.record` does, and its `error.fields` come back to the form.
- `src/los/web/templates/forms/`: a macro that draws one field with its badge for the class, the requirement IDs as links to the why page, and a link to its history; a macro for a whole entity form with the provenance inputs that the fact pattern needs (source, as-of date, verification status, supporting document, and a change reason that is required when a value changes).
- `src/los/web/routes/facts.py`: `GET /e/{entity}/{id}` (`facts.get`: all current facts of one entity with provenance), `GET /e/{entity}/{id}/edit` and `POST` (`facts.record`; on an outcome that is not `ok`, show the form again with each message at its field), `GET /e/{entity}/{id}/{attribute}/history` (`facts.history`: every version, oldest first, with who and why), `GET /why/{entity}/{attribute}` (`why.attribute`: the label and help of the catalog, the class in words, each requirement row, the paragraph of the specification, and the rules that read the attribute).
- `src/los/web/markdown.py`: `to_html(markdown_text) -> str` with `markdown-it-py` (HTML in the source is escaped). The operations return Markdown; only the screen makes HTML.
- A restricted entity (`monitoring_information`) has no page here: the operation answers 404, and the page answers 404, for every role.
- Use the classes of `src/los/web/static/los.css`. For a class that the area needs and the file lacks, add `src/los/web/static/<area>.css` and load it in the block `extra_css` of `base.html`.
- Tests: the input kind for each type; `Tri` has three choices; a derived field is read-only; a bad money value gives an error at the field and writes nothing; a change with no reason is refused; the history shows two versions after a change; the why page of `party.date_of_birth` shows a requirement row; the restricted entity gives 404; `to_html` escapes HTML.
- When an outcome is not `ok`, show the same page with `error.message`, each message of `error.fields` at its field, and `error.blockers` as a list with the specification ID of each blocker. Never show a stack trace.
- If a page needs data or an act that no operation gives, do not go around the rule. Add the operation in `src/los/operations/extra_d02.py` (thin, as architecture section 13.1 says) with an API test in `tests/api/test_extra_d02.py` that carries `pytest.mark.operation(...)`, and name it in the record. If the function below the operation is absent too, stop as blocked and say which one.

## Do not change

- `src/los/web/app.py`, `base.html` and `los.css` (unless this step owns them).
- Everything outside `src/los/web/` and `tests/web/`, except the two `extra` files of this step.
- `scripts/check_api_parity.py`.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- A person can change any collected fact of the seed data from the browser and see the old value in the history.
- The gate passes.

## Record

Gate: the full `gate` command. Result: pass (23 new tests, 1227 in all, parity 0 problems), 2026-12-04.

Decisions for later steps:

- `los.web.forms`: `fields_for(entity_description, current_facts, only=None) -> list[Field]`, `form_values(form) -> dict` (posted names are `v_<attribute>`), `with_errors`, `message_fields`, `input_kind`, `SOURCE_CHOICES`, `VERIFICATION_CHOICES`. `Field` has `kind` (text, number, date, tri, bool, select, json), `editable`, `value`, `options`, `step`, `provenance`, `error`.
- `forms/macros.html`: `field_row(f, entity, entity_id)`, `provenance_inputs(...)`, `entity_form(...)`. A Bool check box sends a hidden `false` when the current value is `true`, so that a person can clear it.
- `los.web.markdown.to_html(text)`: HTML in the source is escaped; tables are on.
- Routes in `routes/facts.py`: `GET /e/{entity}/{id}`, `GET|POST /e/{entity}/{id}/edit`, `GET /e/{entity}/{id}/{attribute}/history`, `GET /why/{entity}/{attribute}`. A restricted entity gives 404 on all of them.
- The 422 from `facts.record` has empty `error.fields` (see `docs/spec/issues/h02-api-facts-invalid-fact-fields.md`), so `message_fields` finds the attribute from the `entity.attribute:` text of the message.
- No extra operation was needed.

## Resume notes

(none)

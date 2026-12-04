---
id: d02-web-forms
status: pending
depends_on: [d01-web-shell, c16-services-intake]
touches:
  - src/los/web/forms.py
  - src/los/web/spec_text.py
  - src/los/web/routes/facts.py
  - src/los/web/templates/forms/*
  - src/los/web/templates/facts/*
  - src/los/web/static/forms.css
  - tests/web/test_forms.py
  - tests/web/test_spec_text.py
  - docs/spec/issues/d02-web-forms-*.md
lane: none
gate: python3 scripts/dev.py test tests/web/test_forms.py tests/web/test_spec_text.py && python3 scripts/dev.py check
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Write the forms that the catalog drives, the fact history and the page that says why a field exists

The central idea of the project on one screen: a field is on the form because a row of the specification puts it there. The form is built from the catalog, and each field links to the requirement behind it and to the history of its value.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II sections 0.2, 0.3 and 0.4.
- `plans/los-poc/architecture.md`: sections 5, 7 and 8.
- `plans/los-poc/architecture.md`: sections 12 and 13.
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- Follow architecture section 13: pages rendered on the server, plain HTML forms, post then redirect, no JavaScript framework and no build step. A route calls services and process functions; it holds no rule and no SQL.
- `src/los/web/forms.py`: `fields_for(catalog, entity, current_facts, only=None) -> list[Field]` (label, input kind from the type, the options of the code set, the current value as text, the class M/E/D/O, the requirement IDs, the provenance of the current fact). Input kinds: text; number with the right step for `Money`, `Rate`, `Ratio`, `Int`; date; a three-way choice `Y` / `N` / `Unknown` for `Tri` (never a check box, because `Unknown` is a value); a check box for `Bool`; a select for `Code`; a text area with JSON for `Record`. A class D field is shown and can not be edited. `parse_form(catalog, entity, form) -> (values, errors)` turns the posted text into typed values with `los.types.decode`; an empty field means no change.
- `src/los/web/templates/forms/`: a macro that draws one field with its badge for the class, the requirement IDs as links to the why page, and a link to its history; a macro for a whole entity form with the provenance inputs that the fact pattern needs (source, as-of date, verification status, supporting document, and a change reason that is required when a value changes).
- `src/los/web/routes/facts.py`: `GET /e/{entity}/{id}` (all current facts of one entity with provenance), `GET /e/{entity}/{id}/edit` and `POST` (through `services.facts.record_facts`; on a `FactError` show the form again with the message at the field), `GET /e/{entity}/{id}/{attribute}/history` (every version, oldest first, with who and why), `GET /why/{entity}/{attribute}` (the label and help of the catalog, the class in words, each requirement row of Part I and the paragraph of Part II section 3 that names the attribute, and the rules that read it: search `facts_read` of the determinations).
- `src/los/web/spec_text.py`: `requirement_row(spec_text, req_id) -> dict | None` (the table row of Part I with that ID), `section_text(spec_text, heading_prefix) -> str`, `to_html(markdown_text) -> str` with `markdown-it-py` (HTML in the source is escaped). Read the specification file once for each process.
- A restricted entity (`monitoring_information`) has no page here: answer 404 for it, for every role.
- Use the classes of `src/los/web/static/los.css`. For a class that the area needs and the file lacks, add `src/los/web/static/<area>.css` and load it in the block `extra_css` of `base.html`.
- Tests: the input kind for each type; `Tri` has three choices; a derived field is read-only; a bad money value gives an error at the field and writes nothing; a change with no reason is refused; the history shows two versions after a change; the why page of `party.date_of_birth` shows a requirement row; the restricted entity gives 404.

## Do not change

- `src/los/web/app.py`, `base.html` and `los.css` (unless this step owns them).
- Everything outside `src/los/web/` and `tests/web/`.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- A person can change any collected fact of the seed data from the browser and see the old value in the history.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes).

## Resume notes

(none)

---
id: h02-api-facts
status: done
depends_on: [h01-api-core, c16-services-intake]
touches:
  - src/los/operations/catalog.py
  - src/los/operations/facts.py
  - src/los/operations/why.py
  - src/los/operations/spec_text.py
  - tests/api/test_catalog.py
  - tests/api/test_facts.py
  - tests/api/test_why.py
  - docs/spec/issues/h02-api-facts-*.md
lane: none
gate: python3 scripts/dev.py test tests/api/test_catalog.py tests/api/test_facts.py tests/api/test_why.py && python3 scripts/dev.py check && python3 scripts/check_api_parity.py --require catalog.entities catalog.entity catalog.code_set facts.get facts.record facts.history why.attribute
claimed_by: claude sonnet
claimed_at: "2026-12-04T19:03:23Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Write the operations for the catalog, the facts and the reason for each field

The central idea of the project, for a client with no screen: the catalog says which facts exist and why, and one operation records a fact with its source. A screen builds its forms from the same answers.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II sections 0.2, 0.3 and 0.4.
- `plans/los-poc/architecture.md`: sections 5, 7 and 8.
- `plans/los-poc/architecture.md`: sections 12 and 13.
- `scripts/check_api_parity.py` (the docstring).
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- Follow architecture section 13.1. An operation is thin: read the call, call one service function or one process function with `by=call.user["user_id"]`, return the result. It holds no rule and no threshold. Give the name, the method, the path and each keyword of `@operation` as plain text: `scripts/check_api_parity.py` reads the source.
- The operations of this step:

| Operation | Method | Path (below `/api/v1`) | Roles | What it does |
| --- | --- | --- | --- | --- |
| `catalog.entities` | GET | `/catalog/entities` | any user | Each entity: name, parents, child entities, restricted or not. |
| `catalog.entity` | GET | `/catalog/entities/{entity}` | any user | The attributes of one entity: name, label, help, type, obligation class (M, E, D, O), code set with its codes, requirement IDs. All that a client needs to draw a form. |
| `catalog.code_set` | GET | `/catalog/code-sets/{code_set}` | any user | The codes of one code set with their labels. |
| `facts.get` | GET | `/entities/{entity}/{entity_id}/facts` | any user | The current facts of one entity, each with its provenance (source, as-of date, verification status, who, when). |
| `facts.record` | POST | `/entities/{entity}/{entity_id}/facts` | any user | Record facts through `services.facts.record_facts`. Body: `values` (Object: attribute to text), `source` (Code), and optional `as_of_date`, `verification_status`, `supporting_document_id`, `change_reason`. |
| `facts.history` | GET | `/entities/{entity}/{entity_id}/facts/{attribute}/history` | any user | Each version of one fact, oldest first, with who and why. |
| `why.attribute` | GET | `/why/{entity}/{attribute}` | any user | Why a field exists: the label and help, the class in words, each requirement row of Part I, the paragraph of Part II section 3 that names the attribute, and the rules that read it. |

- Result shapes: a list is `{"items": [...]}`; a command that makes a thing returns its ID (`{"application_id": ...}`) and, where the state can change, the new `status`; a command on an existing thing returns the changed thing or `{"ok": true}`. Use the attribute names of the catalog as keys. Write the shape of each result in the docstring of its handler: the docstring is the contract for a client.
- `facts.record` decodes each cell of `values` with the type of its attribute in the catalog. A cell that does not decode, an attribute that the entity does not have, a derived attribute (class D), or a changed value with no `change_reason`, is 422 `invalid_fact` with the attribute in `fields`, and nothing is written. An empty text means no change.
- A restricted entity (`monitoring_information`) has no facts here: `facts.get`, `facts.record` and `facts.history` answer 404 for it, for each role. `catalog.entity` shows that it is restricted and lists no values.
- `src/los/operations/spec_text.py` (helpers, no operation): `requirement_row(spec_text, req_id) -> dict | None` (the table row of Part I with that ID) and `section_text(spec_text, heading_prefix) -> str`. Read the specification file once for each process. `why.attribute` returns Markdown text, not HTML: a screen renders it.
- `why.attribute` finds the rules that read an attribute in `facts_read` of the stored determinations.
- Tests: the form data of `party` has `date_of_birth` with its type and a requirement ID; a `Tri` attribute has no code set and the type `Tri`; record a fact and read it back with its provenance; a bad money text is 422 at the field and writes nothing; a change with no reason is refused; the history shows two versions after a change; the restricted entity is 404 for a compliance user too; `why.attribute` of `party.date_of_birth` has a requirement row.
- Tests in `tests/api/`: call each operation over HTTP with the fixture `api` (the API application with no screens). Each test carries `pytest.mark.operation("<name>")` for the operations that it calls. Each command has a test of the success and a test of one refusal (a role, a gate, a control or a bad value) that asserts the status and `error.code`. Assert money as text (`"1250.00"`).
- If a function of an earlier step does not give what an operation needs, do not put the logic in the operation: stop as blocked and say which function is absent. A small read model (a SELECT that joins tables for a list) can be in the operation module, with the comment `# read model`.

## Do not change

- `src/los/operations/registry.py` and `src/los/api/` (unless this step owns them).
- The operation modules of other steps.
- Everything below the operations: rules, workflow, services, data. `scripts/check_api_parity.py`.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- A client with no screen can read which facts an entity has, record one, and read its history.
- The gate passes.

## Record

Gate: the full `gate` command. Result: 26 new tests pass, `dev.py check` passes (1194 tests), parity has 0 problems. Date: 2026-12-04.

Decisions:

- Deviation: `error.fields` of a 422 `invalid_fact` from `facts.record` is empty, because `registry.py` is not in `touches`. The message starts with `entity.attribute:`. See `docs/spec/issues/h02-api-facts-invalid-fact-fields.md`.
- A restricted entity, an unknown entity and an absent entity row are all 404 for `facts.*`.
- `spec_text.py`: `load_spec_text()`, `requirement_row(spec_text, req_id)`, `section_text(spec_text, heading_prefix)`.
- A fact in a result: `{attribute, value (text), fact_id, source, as_of_date, verification_status, collected_by, collected_at, supporting_document_id, changed_by, change_reason, superseded_at}`.

Operations and results:

- `catalog.entities`: `{items: [{entity, parents, children, restricted, description}]}`.
- `catalog.entity`: `{entity, restricted, parents, attributes: [{attribute, label, help, type, obligation_class, code_set (or null), codes: [{code, label}], spec_ids}]}`.
- `catalog.code_set`: `{code_set, items: [{code, label}]}`.
- `facts.get`: `{entity, entity_id, facts: {attribute: fact}}`.
- `facts.record`: `{ok: true, facts: {attribute: fact}}`.
- `facts.history`: `{items: [fact]}`, oldest first.
- `why.attribute`: `{entity, attribute, label, help, obligation_class, class_text, requirements, specification_rows, rules, markdown}`.

## Resume notes

(none)

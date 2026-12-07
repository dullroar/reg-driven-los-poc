---
id: a05-facts
status: done
depends_on: [a04-db]
touches:
  - src/los/facts.py
  - tests/test_facts.py
  - docs/spec/issues/a05-facts-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require F-1 F-2 F-3
claimed_by: claude sonnet
claimed_at: "2026-12-04T17:45:38Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Write the fact store: every value with its source, never overwritten

Layer 4. The fact pattern of specification section 0.4 is the organizing principle of the whole system: collect a fact once, keep its source, derive classifications from it.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 0.4 (F-1 to F-4).
- `plans/los-poc/architecture.md`: section 7 (the `FactStore` interface is fixed there).

## Change

- `src/los/facts.py`: the frozen dataclass `Fact` and the class `FactStore(conn, catalog, clock)` with `set`, `get`, `current`, `history` exactly as architecture section 7 shows, and the list `listeners`.
- `set` validates against the catalog: the entity row exists, the attribute exists, the value encodes for its type, a code is in its code set. A failure raises `FactError` (from `los.errors`) with a message that a screen can show.
- An entity that the catalog marks as restricted (`monitoring_information`) is refused by `set`, `get`, `current` and `history` with `RestrictedError`, unless the caller passes the keyword `restricted_ok=True`. Only `los.monitoring` (a later step) passes it.
- `set` on an attribute of class `D` is refused unless `source="system_derived"`. This is the storage half of F-3: a person can not key in a derived value. Mark it with `@implements("F-3")`.
- A change writes the new row and closes the old row in one transaction. `change_reason` is required when a current value exists. An equal value writes nothing and returns the current fact.
- After the write, call each listener with `(old_fact_or_None, new_fact)`. A listener error must not lose the fact: let it rise after the transaction of the fact is committed.
- Mark the class with `@implements("F-1", "F-2", "029", "211", "212")`.
- Tests with `pytestmark = pytest.mark.spec("F-1", "F-2", "F-3")`: each provenance field is stored; history is oldest first; the old row gets `superseded_at`; `Unknown` is stored as `Unknown` and an absent fact is `None`; a derived attribute refuses a staff source; an unknown code is refused; a restricted entity is refused; listeners get old and new.

## Do not change

- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- a04-db: the `fact` table, its triggers, the fixtures `conn`, `catalog`, `clock` in `tests/conftest.py`.

## Done when

- No SQL in this module formats a value into the SQL text.
- The gate passes.

## Record

Gate: `python3 scripts/dev.py check && python3 scripts/trace.py require F-1 F-2 F-3`. Result: pass (214 tests). Date: 2026-12-04.

Decisions for later steps:

- `FactStore.set(entity, entity_id, attribute, value, *, source, collected_by, as_of_date=None, verification_status="unverified", supporting_document_id=None, change_reason=None, restricted_ok=False) -> Fact`. `get`, `current` and `history` take `restricted_ok` too.
- `Fact.value` is decoded (Decimal, date, ...). The text `Unknown` is accepted for any type and stays `Unknown`.
- The key row of the entity must exist (`FactError` if not). The superseded row gets `changed_by = collected_by`.
- Listeners run after the commit, all of them; the first error rises at the end. An equal value calls no listener.

## Resume notes

(none)

---
id: 03-fixtures
status: done
depends_on: [02-root-cause]
touches:
  - tests/conftest.py
  - tests/api/conftest.py
  - tests/web/conftest.py
  - tests/test_runtime.py
  - plans/archive/test-gate-performance/records/fixtures.md
lane: none
gate: python3 scripts/dev.py test tests/test_runtime.py tests/api tests/web && test -s plans/archive/test-gate-performance/records/fixtures.md
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-12T17:54:00Z"
evidence: Both gate conditions verified on 2026-12-12. Runtime, API and web pytest reported 1,790 passed. The record passed test -s. The detached wrapper did not retain its composite exit code. Worker-path checks passed. See records/fixtures.md.
---

# Fixtures

Measure the API and web database fixtures with the root-cause fix. If setup remains costly, build each equivalent initial database once per worker and use SQLite backup to make an isolated copy for each test. Keep the existing seed, clock, connection settings and data modes. Preserve tests that verify initialization, migrations, constraints, pragmas or seed errors through the real loader. Confirm mutation in one fixture cannot affect the next and separate xdist workers cannot see each other's changes. Record the fixture count and timing, or the profile evidence for keeping the current fixtures.

## Record

Record the gate command, result and date in `evidence`.

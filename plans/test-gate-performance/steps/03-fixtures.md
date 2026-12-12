---
id: 03-fixtures
status: pending
depends_on: [02-root-cause]
touches:
  - tests/conftest.py
  - tests/api/conftest.py
  - tests/web/conftest.py
  - tests/test_runtime.py
  - plans/test-gate-performance/records/fixtures.md
lane: none
gate: python3 scripts/dev.py test tests/test_runtime.py tests/api tests/web && test -s plans/test-gate-performance/records/fixtures.md
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Fixtures

Measure the API and web database fixtures with the root-cause fix. If setup remains costly, build each equivalent initial database once per worker and use SQLite backup to make an isolated copy for each test. Keep the existing seed, clock, connection settings and data modes. Preserve tests that verify initialization, migrations, constraints, pragmas or seed errors through the real loader. Confirm mutation in one fixture cannot affect the next and separate xdist workers cannot see each other's changes. Record the fixture count and timing, or the profile evidence for keeping the current fixtures.

## Record

Record the gate command, result and date in `evidence`.

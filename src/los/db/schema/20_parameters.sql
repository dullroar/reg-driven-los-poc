-- Parameters: configuration, not loan data (specification Part II section 1, control IC-7).
-- One row for each version of a parameter. A change is a new row. Only `effective_to` of the old row is updated.
-- Every statement can run again with no effect (IF NOT EXISTS).

CREATE TABLE IF NOT EXISTS parameter (
    parameter_version_id INTEGER PRIMARY KEY AUTOINCREMENT,
    parameter TEXT NOT NULL CHECK (parameter <> ''),
    scope TEXT NOT NULL DEFAULT 'institution',
    value TEXT NOT NULL,
    type TEXT NOT NULL CHECK (type <> ''),
    unit TEXT NOT NULL DEFAULT '',
    effective_from TEXT NOT NULL CHECK (effective_from <> ''),
    effective_to TEXT,
    mark TEXT NOT NULL DEFAULT '',
    source TEXT NOT NULL DEFAULT '',
    decision TEXT NOT NULL DEFAULT '',
    approved_by TEXT NOT NULL CHECK (approved_by <> ''),
    approved_at TEXT NOT NULL CHECK (approved_at <> ''),
    UNIQUE (parameter, effective_from)
) STRICT;

CREATE INDEX IF NOT EXISTS parameter_by_name ON parameter (parameter, effective_from);

-- The annual tables (conforming limit, HPML appraisal exemption, NFIP limits).
-- The name of a value is `<table_name>.<year>.<key>`.
CREATE TABLE IF NOT EXISTS annual_table (
    annual_table_id INTEGER PRIMARY KEY AUTOINCREMENT,
    table_name TEXT NOT NULL CHECK (table_name <> ''),
    year INTEGER NOT NULL,
    key TEXT NOT NULL CHECK (key <> ''),
    value TEXT NOT NULL,
    source TEXT NOT NULL DEFAULT '',
    UNIQUE (table_name, year, key)
) STRICT;

-- The counties of the chartered territory (the value of the parameter `chartered_territory`).
CREATE TABLE IF NOT EXISTS territory (
    state_fips TEXT NOT NULL,
    county_fips TEXT PRIMARY KEY CHECK (county_fips <> ''),
    county_name TEXT NOT NULL DEFAULT ''
) STRICT;

-- A proposed change of a parameter. `status` is `proposed` or `approved`.
-- The approver is another user than the proposer (IC-7). The code checks it.
CREATE TABLE IF NOT EXISTS parameter_change (
    change_id TEXT PRIMARY KEY CHECK (change_id <> ''),
    parameter TEXT NOT NULL CHECK (parameter <> ''),
    new_value TEXT NOT NULL,
    effective_from TEXT NOT NULL CHECK (effective_from <> ''),
    proposed_by TEXT NOT NULL CHECK (proposed_by <> ''),
    proposed_at TEXT NOT NULL CHECK (proposed_at <> ''),
    approved_by TEXT,
    approved_at TEXT,
    source TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'proposed' CHECK (status IN ('proposed', 'approved')),
    CHECK (approved_by IS NULL OR approved_by <> proposed_by)
) STRICT;

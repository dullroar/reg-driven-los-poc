-- The regulatory reports (specification 7.3 G-08, section 10 IC-5, requirements 080 and 105 to 120).
-- `row` and `problems` hold JSON. Money and control totals are text of a Decimal.
-- Every statement can run again with no effect (IF NOT EXISTS).

-- One register row for each credit request and quarter. A new build replaces the row of an open quarter.
CREATE TABLE IF NOT EXISTS hmda_register_row (
    application_id TEXT NOT NULL CHECK (application_id <> ''),
    credit_request_id TEXT NOT NULL CHECK (credit_request_id <> ''),
    quarter TEXT NOT NULL CHECK (quarter GLOB '[0-9][0-9][0-9][0-9]Q[1-4]'),
    "row" TEXT NOT NULL DEFAULT '{}',
    validated INTEGER NOT NULL CHECK (validated IN (0, 1)),
    problems TEXT NOT NULL DEFAULT '[]',
    built_at TEXT NOT NULL CHECK (built_at <> ''),
    PRIMARY KEY (credit_request_id, quarter)
) STRICT;

-- A credit request that stays off the register, with the reason and who documented it.
CREATE TABLE IF NOT EXISTS hmda_exclusion (
    credit_request_id TEXT PRIMARY KEY CHECK (credit_request_id <> ''),
    reason TEXT NOT NULL CHECK (reason <> ''),
    documented_by TEXT NOT NULL CHECK (documented_by <> '')
) STRICT;

-- G-08: a locked quarter does not change.
CREATE TABLE IF NOT EXISTS hmda_quarter_lock (
    quarter TEXT PRIMARY KEY CHECK (quarter GLOB '[0-9][0-9][0-9][0-9]Q[1-4]'),
    locked_at TEXT NOT NULL CHECK (locked_at <> ''),
    locked_by TEXT NOT NULL CHECK (locked_by <> '')
) STRICT;

-- IC-5: the count and the control total of an interface batch, and its state.
CREATE TABLE IF NOT EXISTS interface_batch (
    batch_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL CHECK (name <> ''),
    record_count INTEGER NOT NULL CHECK (record_count >= 0),
    control_total TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('built', 'sent', 'accepted', 'held')),
    built_at TEXT NOT NULL CHECK (built_at <> '')
) STRICT;

-- The origination snapshot is written by the booking step. The report modules read it (requirement 103).
-- The step c13-closing owns the table and its triggers. This statement only lets the reports run alone.
CREATE TABLE IF NOT EXISTS origination_snapshot (
    loan_id TEXT PRIMARY KEY CHECK (loan_id <> ''),
    written_at TEXT NOT NULL CHECK (written_at <> ''),
    written_by TEXT NOT NULL CHECK (written_by <> ''),
    content TEXT NOT NULL DEFAULT '{}'
) STRICT;

-- The origination snapshot (specification 3.13, requirements 103 and 197, control IC-3).
-- One row for each loan, written once at booking. `content` is JSON. A row is never changed and never deleted.
-- Every statement can run again with no effect (IF NOT EXISTS).

CREATE TABLE IF NOT EXISTS origination_snapshot (
    loan_id TEXT PRIMARY KEY CHECK (loan_id <> ''),
    written_at TEXT NOT NULL CHECK (written_at <> ''),
    written_by TEXT NOT NULL CHECK (written_by <> ''),
    content TEXT NOT NULL CHECK (json_valid(content))
) STRICT;

CREATE TRIGGER IF NOT EXISTS origination_snapshot_no_update BEFORE UPDATE ON origination_snapshot
BEGIN
    SELECT RAISE(ABORT, 'an origination snapshot is never changed (103)');
END;

CREATE TRIGGER IF NOT EXISTS origination_snapshot_no_delete BEFORE DELETE ON origination_snapshot
BEGIN
    SELECT RAISE(ABORT, 'an origination snapshot is never deleted (103)');
END;

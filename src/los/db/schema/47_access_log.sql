-- Access log of the restricted store for monitoring information (specification 3.8, MI-2, 127).
-- One row for each read or write attempt, allowed or not. A row is never changed or deleted.
-- `roles` is a JSON array of the roles that the user held at the time.
-- Every statement can run again with no effect (IF NOT EXISTS).

CREATE TABLE IF NOT EXISTS access_log (
    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
    at TEXT NOT NULL CHECK (at <> ''),
    user_id TEXT NOT NULL CHECK (user_id <> ''),
    roles TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(roles) AND json_type(roles) = 'array'),
    action TEXT NOT NULL CHECK (action IN ('read', 'write')),
    entity TEXT NOT NULL CHECK (entity <> ''),
    application_id TEXT NOT NULL CHECK (application_id <> ''),
    party_id TEXT NOT NULL CHECK (party_id <> ''),
    allowed INTEGER NOT NULL CHECK (allowed IN (0, 1)),
    reason TEXT NOT NULL DEFAULT ''
) STRICT;

CREATE INDEX IF NOT EXISTS access_log_by_application ON access_log (application_id, log_id);

CREATE TRIGGER IF NOT EXISTS access_log_refuse_update
BEFORE UPDATE ON access_log
BEGIN
    SELECT RAISE(ABORT, 'access_log rows are never changed (MI-2)');
END;

CREATE TRIGGER IF NOT EXISTS access_log_refuse_delete
BEFORE DELETE ON access_log
BEGIN
    SELECT RAISE(ABORT, 'access_log rows are never deleted (MI-2)');
END;

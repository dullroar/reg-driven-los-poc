-- A refusal is an immutable decision on one override request.
CREATE TABLE IF NOT EXISTS determination_override_refusal (
    override_id INTEGER PRIMARY KEY REFERENCES determination_override (override_id),
    refused_by TEXT NOT NULL CHECK (length(trim(refused_by)) > 0),
    refused_at TEXT NOT NULL CHECK (length(trim(refused_at)) > 0),
    reason TEXT NOT NULL CHECK (length(trim(reason)) > 0)
) STRICT;

CREATE TRIGGER IF NOT EXISTS override_refusal_pending_only
BEFORE INSERT ON determination_override_refusal
WHEN EXISTS (SELECT 1 FROM determination_override_refusal r WHERE r.override_id = NEW.override_id)
OR NOT EXISTS (
    SELECT 1 FROM determination_override o WHERE o.override_id = NEW.override_id
    AND o.approved_by IS NULL AND o.requested_by <> NEW.refused_by
)
BEGIN
    SELECT RAISE(ABORT, 'refusal needs a pending request and a different reviewer');
END;

-- REPLACE may skip delete triggers when recursive triggers are disabled.
CREATE TRIGGER IF NOT EXISTS override_refused_parent_no_replace
BEFORE INSERT ON determination_override
WHEN EXISTS (SELECT 1 FROM determination_override_refusal r WHERE r.override_id = NEW.override_id)
BEGIN
    SELECT RAISE(ABORT, 'a refused override cannot be replaced');
END;

CREATE TRIGGER IF NOT EXISTS override_refused_parent_no_move
BEFORE UPDATE OF override_id ON determination_override
WHEN EXISTS (SELECT 1 FROM determination_override_refusal r WHERE r.override_id = NEW.override_id)
BEGIN
    SELECT RAISE(ABORT, 'a refused override cannot be replaced');
END;

CREATE TRIGGER IF NOT EXISTS override_refusal_no_update
BEFORE UPDATE ON determination_override_refusal
BEGIN
    SELECT RAISE(ABORT, 'refusal records are immutable');
END;

CREATE TRIGGER IF NOT EXISTS override_refusal_no_delete
BEFORE DELETE ON determination_override_refusal
BEGIN
    SELECT RAISE(ABORT, 'refusal records are immutable');
END;

CREATE TRIGGER IF NOT EXISTS override_refused_request_no_update
BEFORE UPDATE ON determination_override
WHEN EXISTS (SELECT 1 FROM determination_override_refusal r WHERE r.override_id = OLD.override_id)
BEGIN
    SELECT RAISE(ABORT, 'a refused override is immutable');
END;

CREATE TRIGGER IF NOT EXISTS override_terminal_approval_no_change
BEFORE UPDATE OF approved_by ON determination_override
WHEN OLD.approved_by IS NOT NULL AND NEW.approved_by IS NOT OLD.approved_by
BEGIN
    SELECT RAISE(ABORT, 'an approved override cannot be decided again');
END;

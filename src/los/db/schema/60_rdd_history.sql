-- Release history and immutable evidence captured at the existing write boundaries.
CREATE TABLE IF NOT EXISTS rdd_release (
    bundle_id TEXT PRIMARY KEY,
    lock_json TEXT NOT NULL CHECK (json_valid(lock_json)),
    parameters_json TEXT NOT NULL CHECK (json_valid(parameters_json))
) STRICT;

CREATE TABLE IF NOT EXISTS rdd_binding (
    singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
    bundle_id TEXT NOT NULL REFERENCES rdd_release(bundle_id)
) STRICT;

CREATE TABLE IF NOT EXISTS rdd_determination_history (
    determination_id INTEGER PRIMARY KEY REFERENCES determination(determination_id),
    bundle_id TEXT REFERENCES rdd_release(bundle_id),
    reads_json TEXT NOT NULL CHECK (json_valid(reads_json)),
    status TEXT NOT NULL CHECK (status IN ('matched', 'divergent', 'checkout_mismatch', 'unavailable'))
) STRICT;

CREATE TABLE IF NOT EXISTS rdd_snapshot_history (
    loan_id TEXT PRIMARY KEY REFERENCES origination_snapshot(loan_id),
    bundle_id TEXT REFERENCES rdd_release(bundle_id),
    evidence_json TEXT NOT NULL CHECK (json_valid(evidence_json))
) STRICT;

CREATE TRIGGER IF NOT EXISTS rdd_snapshot_capture AFTER INSERT ON origination_snapshot
BEGIN
    INSERT INTO rdd_snapshot_history (loan_id, bundle_id, evidence_json)
    SELECT NEW.loan_id, (SELECT bundle_id FROM rdd_binding WHERE singleton = 1), json_group_array(json_object(
        'determination_id', json_extract(j.value, '$.determination_id'),
        'bundle_id', h.bundle_id,
        'status', coalesce(h.status, 'unavailable'),
        'reads', json(coalesce(h.reads_json, '[]'))))
    FROM json_each(NEW.content, '$.determinations') j
    LEFT JOIN rdd_determination_history h ON h.determination_id = json_extract(j.value, '$.determination_id');
END;

CREATE TRIGGER IF NOT EXISTS rdd_release_no_update BEFORE UPDATE ON rdd_release BEGIN
    SELECT RAISE(ABORT, 'release history is immutable');
END;
CREATE TRIGGER IF NOT EXISTS rdd_release_no_replace BEFORE INSERT ON rdd_release
WHEN EXISTS (SELECT 1 FROM rdd_release WHERE bundle_id = NEW.bundle_id) BEGIN
    SELECT RAISE(ABORT, 'release history is immutable');
END;
CREATE TRIGGER IF NOT EXISTS rdd_release_no_delete BEFORE DELETE ON rdd_release BEGIN
    SELECT RAISE(ABORT, 'release history is immutable');
END;
CREATE TRIGGER IF NOT EXISTS rdd_determination_no_update BEFORE UPDATE ON rdd_determination_history BEGIN
    SELECT RAISE(ABORT, 'determination history is immutable');
END;
CREATE TRIGGER IF NOT EXISTS rdd_determination_no_replace BEFORE INSERT ON rdd_determination_history
WHEN EXISTS (SELECT 1 FROM rdd_determination_history WHERE determination_id = NEW.determination_id) BEGIN
    SELECT RAISE(ABORT, 'determination history is immutable');
END;
CREATE TRIGGER IF NOT EXISTS rdd_determination_no_delete BEFORE DELETE ON rdd_determination_history BEGIN
    SELECT RAISE(ABORT, 'determination history is immutable');
END;
CREATE TRIGGER IF NOT EXISTS rdd_snapshot_no_update BEFORE UPDATE ON rdd_snapshot_history BEGIN
    SELECT RAISE(ABORT, 'snapshot history is immutable');
END;
CREATE TRIGGER IF NOT EXISTS rdd_snapshot_no_replace BEFORE INSERT ON rdd_snapshot_history
WHEN EXISTS (SELECT 1 FROM rdd_snapshot_history WHERE loan_id = NEW.loan_id) BEGIN
    SELECT RAISE(ABORT, 'snapshot history is immutable');
END;
CREATE TRIGGER IF NOT EXISTS rdd_snapshot_no_delete BEFORE DELETE ON rdd_snapshot_history BEGIN
    SELECT RAISE(ABORT, 'snapshot history is immutable');
END;

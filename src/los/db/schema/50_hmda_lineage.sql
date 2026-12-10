-- IC-4: the sources captured together with each register row. Older locked rows
-- have no fabricated backfill. Re-running init-db installs this table and controls.
CREATE TABLE IF NOT EXISTS hmda_register_lineage (
    credit_request_id TEXT NOT NULL,
    quarter TEXT NOT NULL,
    sources TEXT NOT NULL CHECK (json_valid(sources) AND json_type(sources) = 'object'),
    PRIMARY KEY (credit_request_id, quarter),
    FOREIGN KEY (credit_request_id, quarter)
        REFERENCES hmda_register_row (credit_request_id, quarter) ON DELETE CASCADE
) STRICT;

CREATE TRIGGER IF NOT EXISTS hmda_row_locked_insert BEFORE INSERT ON hmda_register_row
WHEN EXISTS (SELECT 1 FROM hmda_quarter_lock WHERE quarter = NEW.quarter)
BEGIN SELECT RAISE(ABORT, 'locked HMDA quarter cannot change'); END;
CREATE TRIGGER IF NOT EXISTS hmda_row_locked_update BEFORE UPDATE ON hmda_register_row
WHEN EXISTS (SELECT 1 FROM hmda_quarter_lock WHERE quarter IN (OLD.quarter, NEW.quarter))
BEGIN SELECT RAISE(ABORT, 'locked HMDA quarter cannot change'); END;
CREATE TRIGGER IF NOT EXISTS hmda_row_locked_delete BEFORE DELETE ON hmda_register_row
WHEN EXISTS (SELECT 1 FROM hmda_quarter_lock WHERE quarter = OLD.quarter)
BEGIN SELECT RAISE(ABORT, 'locked HMDA quarter cannot change'); END;
CREATE TRIGGER IF NOT EXISTS hmda_lineage_locked_insert BEFORE INSERT ON hmda_register_lineage
WHEN EXISTS (SELECT 1 FROM hmda_quarter_lock WHERE quarter = NEW.quarter)
BEGIN SELECT RAISE(ABORT, 'locked HMDA lineage cannot change'); END;
CREATE TRIGGER IF NOT EXISTS hmda_lineage_locked_update BEFORE UPDATE ON hmda_register_lineage
WHEN EXISTS (SELECT 1 FROM hmda_quarter_lock WHERE quarter IN (OLD.quarter, NEW.quarter))
BEGIN SELECT RAISE(ABORT, 'locked HMDA lineage cannot change'); END;
CREATE TRIGGER IF NOT EXISTS hmda_lineage_locked_delete BEFORE DELETE ON hmda_register_lineage
WHEN EXISTS (SELECT 1 FROM hmda_quarter_lock WHERE quarter = OLD.quarter)
BEGIN SELECT RAISE(ABORT, 'locked HMDA lineage cannot change'); END;
CREATE TRIGGER IF NOT EXISTS hmda_lock_no_update BEFORE UPDATE ON hmda_quarter_lock
BEGIN SELECT RAISE(ABORT, 'HMDA quarter locks cannot change'); END;
CREATE TRIGGER IF NOT EXISTS hmda_lock_no_delete BEFORE DELETE ON hmda_quarter_lock
BEGIN SELECT RAISE(ABORT, 'HMDA quarter locks cannot be deleted'); END;

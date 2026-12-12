-- Immutable request and party identity for a documented guarantee.
CREATE TABLE IF NOT EXISTS credit_guarantee_scope (
    enhancement_id TEXT PRIMARY KEY REFERENCES credit_enhancement(id),
    credit_request_id TEXT NOT NULL REFERENCES credit_request(id),
    provider_party_id TEXT NOT NULL REFERENCES party(id),
    protected_party_id TEXT NOT NULL REFERENCES party(id),
    CHECK (provider_party_id <> protected_party_id)
) STRICT;
CREATE INDEX IF NOT EXISTS credit_guarantee_provider ON credit_guarantee_scope(provider_party_id);
CREATE TRIGGER IF NOT EXISTS credit_guarantee_scope_no_update BEFORE UPDATE ON credit_guarantee_scope
BEGIN SELECT RAISE(ABORT, 'guarantee identity is immutable'); END;
CREATE TRIGGER IF NOT EXISTS credit_guarantee_scope_no_delete BEFORE DELETE ON credit_guarantee_scope
BEGIN SELECT RAISE(ABORT, 'guarantee identity is immutable'); END;
CREATE TRIGGER IF NOT EXISTS credit_guarantee_scope_no_replace BEFORE INSERT ON credit_guarantee_scope
WHEN EXISTS (SELECT 1 FROM credit_guarantee_scope WHERE enhancement_id = NEW.enhancement_id)
BEGIN SELECT RAISE(ABORT, 'guarantee identity is immutable'); END;
CREATE TRIGGER IF NOT EXISTS credit_guarantee_scope_request_match BEFORE INSERT ON credit_guarantee_scope
WHEN NOT EXISTS (
    SELECT 1 FROM credit_enhancement e
    WHERE e.id = NEW.enhancement_id AND e.credit_request_id = NEW.credit_request_id
)
BEGIN SELECT RAISE(ABORT, 'guarantee request must match its enhancement'); END;

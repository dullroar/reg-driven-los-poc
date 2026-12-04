-- Communications and e-delivery consent (specification 3.10, N-R2, N-R3, RR-1, architecture section 11).
-- A communication row is one delivery of one notice to one recipient. The rendered text is stored in
-- `content` and is never changed. Only `received_at` and `receipt_basis` may be set, and only once.
-- `data_snapshot` holds JSON: the values that the text prints.
-- Every statement can run again with no effect (IF NOT EXISTS).

CREATE TABLE IF NOT EXISTS e_consent (
    e_consent_id TEXT PRIMARY KEY CHECK (e_consent_id <> ''),
    party_id TEXT NOT NULL REFERENCES party (id),
    consented_at TEXT NOT NULL CHECK (consented_at <> ''),
    method TEXT NOT NULL CHECK (method <> ''),
    recorded_by TEXT NOT NULL CHECK (recorded_by <> '')
) STRICT;

CREATE INDEX IF NOT EXISTS e_consent_by_party ON e_consent (party_id, consented_at);

CREATE TABLE IF NOT EXISTS communication (
    communication_id TEXT PRIMARY KEY CHECK (communication_id <> ''),
    application_id TEXT NOT NULL REFERENCES application (id),
    template_id TEXT NOT NULL CHECK (template_id <> ''),
    template_version TEXT NOT NULL CHECK (template_version <> ''),
    recipient_party_id TEXT NOT NULL REFERENCES party (id),
    is_copy INTEGER NOT NULL DEFAULT 0 CHECK (is_copy IN (0, 1)),
    method TEXT NOT NULL CHECK (method IN ('in_person', 'us_mail', 'courier', 'electronic', 'oral')),
    sent_at TEXT NOT NULL CHECK (sent_at <> ''),
    received_at TEXT,
    receipt_basis TEXT CHECK (receipt_basis IS NULL OR receipt_basis IN ('actual', 'presumed')),
    e_consent_id TEXT REFERENCES e_consent (e_consent_id),
    content TEXT NOT NULL CHECK (content <> ''),
    content_sha256 TEXT NOT NULL CHECK (length(content_sha256) = 64),
    data_snapshot TEXT NOT NULL DEFAULT '{}',
    retention_class TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL CHECK (created_at <> ''),
    created_by TEXT NOT NULL CHECK (created_by <> ''),
    CHECK ((received_at IS NULL) = (receipt_basis IS NULL))
) STRICT;

CREATE INDEX IF NOT EXISTS communication_by_application ON communication (application_id, template_id, sent_at);

CREATE TRIGGER IF NOT EXISTS communication_refuse_delete
BEFORE DELETE ON communication
BEGIN
    SELECT RAISE(ABORT, 'communication rows are never deleted (RR-1)');
END;

CREATE TRIGGER IF NOT EXISTS communication_refuse_change
BEFORE UPDATE ON communication
WHEN NEW.communication_id IS NOT OLD.communication_id
    OR NEW.application_id IS NOT OLD.application_id
    OR NEW.template_id IS NOT OLD.template_id
    OR NEW.template_version IS NOT OLD.template_version
    OR NEW.recipient_party_id IS NOT OLD.recipient_party_id
    OR NEW.is_copy IS NOT OLD.is_copy
    OR NEW.method IS NOT OLD.method
    OR NEW.sent_at IS NOT OLD.sent_at
    OR NEW.e_consent_id IS NOT OLD.e_consent_id
    OR NEW.content IS NOT OLD.content
    OR NEW.content_sha256 IS NOT OLD.content_sha256
    OR NEW.data_snapshot IS NOT OLD.data_snapshot
    OR NEW.retention_class IS NOT OLD.retention_class
    OR NEW.created_at IS NOT OLD.created_at
    OR NEW.created_by IS NOT OLD.created_by
BEGIN
    SELECT RAISE(ABORT, 'a communication is never changed, except its receipt (3.10)');
END;

CREATE TRIGGER IF NOT EXISTS communication_receipt_once
BEFORE UPDATE ON communication
WHEN OLD.received_at IS NOT NULL
BEGIN
    SELECT RAISE(ABORT, 'the receipt of a communication is recorded once (3.10)');
END;

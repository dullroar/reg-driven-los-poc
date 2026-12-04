-- The credit decision (specification 3.11, 6.1 WF-3, section 10 IC-1 and IC-2).
-- `delegation` is loaded from `data/reference/delegations.csv`. Amounts and rates are text of a Decimal.
-- `compensating_control` and `term_set` rows are never changed and never deleted.
-- Every statement can run again with no effect (IF NOT EXISTS).

CREATE TABLE IF NOT EXISTS delegation (
    delegation_id TEXT PRIMARY KEY CHECK (delegation_id <> ''),
    role TEXT NOT NULL CHECK (role <> ''),
    user_id TEXT NOT NULL DEFAULT '',
    max_exposure TEXT NOT NULL,
    weakest_risk_rating INTEGER NOT NULL CHECK (weakest_risk_rating BETWEEN 1 AND 14),
    can_approve_exceptions INTEGER NOT NULL CHECK (can_approve_exceptions IN (0, 1)),
    effective_from TEXT NOT NULL DEFAULT '',
    effective_to TEXT NOT NULL DEFAULT '',
    spec_id TEXT NOT NULL DEFAULT ''
) STRICT;

CREATE TABLE IF NOT EXISTS compensating_control (
    control_id TEXT PRIMARY KEY CHECK (control_id <> ''),
    application_id TEXT NOT NULL REFERENCES application (id),
    duty_pair TEXT NOT NULL CHECK (
        duty_pair IN ('enter_facts_vs_approve', 'order_valuation_vs_decide', 'authorize_vs_release', 'change_payee_vs_release')
    ),
    reason TEXT NOT NULL CHECK (reason <> ''),
    approved_by TEXT NOT NULL CHECK (approved_by <> ''),
    approved_at TEXT NOT NULL CHECK (approved_at <> '')
) STRICT;

CREATE INDEX IF NOT EXISTS compensating_control_by_application ON compensating_control (application_id, duty_pair);

CREATE TRIGGER IF NOT EXISTS compensating_control_no_update BEFORE UPDATE ON compensating_control
BEGIN
    SELECT RAISE(ABORT, 'a compensating control row is never changed');
END;

CREATE TRIGGER IF NOT EXISTS compensating_control_no_delete BEFORE DELETE ON compensating_control
BEGIN
    SELECT RAISE(ABORT, 'a compensating control row is never deleted');
END;

CREATE TABLE IF NOT EXISTS term_set (
    term_set_id INTEGER PRIMARY KEY AUTOINCREMENT,
    credit_request_id TEXT NOT NULL REFERENCES credit_request (id),
    stage TEXT NOT NULL CHECK (stage IN ('approved', 'executed', 'booked')),
    amount TEXT NOT NULL,
    rate TEXT NOT NULL,
    maturity_date TEXT NOT NULL,
    first_payment_date TEXT NOT NULL,
    accrual_basis TEXT NOT NULL,
    payment_frequency TEXT NOT NULL,
    payment_amount TEXT NOT NULL,
    recorded_by TEXT NOT NULL CHECK (recorded_by <> ''),
    recorded_at TEXT NOT NULL CHECK (recorded_at <> '')
) STRICT;

CREATE INDEX IF NOT EXISTS term_set_by_request ON term_set (credit_request_id, stage, term_set_id);

CREATE TRIGGER IF NOT EXISTS term_set_no_update BEFORE UPDATE ON term_set
BEGIN
    SELECT RAISE(ABORT, 'a term set row is never changed');
END;

CREATE TRIGGER IF NOT EXISTS term_set_no_delete BEFORE DELETE ON term_set
BEGIN
    SELECT RAISE(ABORT, 'a term set row is never deleted');
END;

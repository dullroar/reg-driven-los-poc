-- Reference tables. `init_db` runs the files of this folder in name order.
-- Every statement can run again with no effect (IF NOT EXISTS).

-- Specification Part II section 0.3 and section 3: the code sets of the catalog.
-- The loader copies `data/reference/code_sets.csv` (and `code_sets.d/`) into this table.
CREATE TABLE IF NOT EXISTS code_set (
    code_set TEXT NOT NULL CHECK (code_set <> ''),
    code TEXT NOT NULL CHECK (code <> ''),
    label TEXT NOT NULL,
    external_scheme TEXT NOT NULL DEFAULT '',
    external_code TEXT NOT NULL DEFAULT '',
    sort_order INTEGER NOT NULL DEFAULT 0,
    spec_section TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (code_set, code)
) STRICT;

-- The system roles (institution decision P-13). The loader copies `data/reference/roles.csv` into this table.
-- A user whose roles are all read-only (`read_only` = 1) cannot change data.
CREATE TABLE IF NOT EXISTS app_role (
    role TEXT PRIMARY KEY CHECK (role <> ''),
    label TEXT NOT NULL CHECK (label <> ''),
    read_only INTEGER NOT NULL DEFAULT 0 CHECK (read_only IN (0, 1)),
    description TEXT NOT NULL DEFAULT '',
    sort_order INTEGER NOT NULL DEFAULT 0
) STRICT;

-- Specification Part II section 2 (logical data model) and the roles of section 10 (internal controls).
-- `roles` is a JSON array of role names, for example '["loan_officer","underwriter"]'.
-- `party_id` is the party that the user works for, for example the evaluator of an appraiser. It is null for most users.
-- The demonstration sign-in reads this table.
CREATE TABLE IF NOT EXISTS app_user (
    user_id TEXT PRIMARY KEY CHECK (user_id <> ''),
    display_name TEXT NOT NULL CHECK (display_name <> ''),
    roles TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(roles) AND json_type(roles) = 'array'),
    party_id TEXT CHECK (party_id <> '')
) STRICT;

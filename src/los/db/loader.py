"""The loader: build the database content from CSV files. The database file is never tracked.

Reference files (`data/reference/`):

- `load_reference(conn, reference_dir)` copies the code sets (`code_sets.csv` and `code_sets.d/`) into the
  table `code_set`.
- `roles.csv` (columns `role,label,read_only,description,sort_order`) fills the table `app_role`.
- `apor.csv` fills the APOR table used by the pricing and HPML rules.
- Other steps own the tables of their own files. A module registers a loader for a file with
  `@reference_loader("holidays.csv")`. The function takes `(conn, path)`. `load_reference` calls each
  registered loader whose file exists in the reference folder. A module must be imported before the call.

Seed files (`data/seed/<scenario>/`):

- `load_seed(conn, catalog, store, seed_dir)` reads the scenario folders in name order.
- `users.csv` fills `app_user` (columns `user_id,display_name,roles,party_id`; `roles` has names with spaces
  between; `party_id` can be empty). Each role must be in `app_role`, so `load_reference` runs first. Each
  `party_id` must be a party when the load ends.
- Each other file `<entity>.csv` has the column `id`, the parent key columns of the entity and one column
  for each attribute that the scenario sets. The loader inserts the key row. Then it calls `FactStore.set`
  for each cell that is not empty, with `source="seed"` and `collected_by="seed"`.
- The optional columns `_source`, `_as_of_date` and `_verification_status` replace the defaults of the row.
- The files of a folder load in an order in which parents come first. The catalog gives the order.
- `settings.csv` has the columns `key,value`. `load_seed` writes each row into `app_setting` only when the
  caller gives `settings=True`. With `set_clock=False`, it does not write the key `demo_now`, which is the
  demonstration clock. `seed_clock(seed_dir)` returns the moment of that key.
- `seed_events.csv` imports supported dated EV-10 denial history after the seed facts. It validates the decision,
  actor, scope and timestamps without firing live event handlers.
- A row that the catalog refuses stops the load with the file name, the line number and the reason.
  The whole load is one transaction: a stop leaves no partial data.
- A module can register a function `(conn, store)` with `@after_seed`, for example to set a derived value.
  `load_seed` calls each one after the seed rows, in the same transaction. A module must be imported before
  the call. This layer imports no service.
"""

from __future__ import annotations

import csv
import json
import sqlite3
from collections.abc import Callable
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from los.catalog import Catalog, load_catalog
from los.db.connection import transaction
from los.db.schema import parent_table
from los.db.views import quote_identifier
from los.errors import FactError, LosError
from los.facts import SOURCES, FactStore
from los.types import UNKNOWN, decode

SEED_USER = "seed"
USERS_FILE = "users.csv"
EXPECTED_FILE = "expected.csv"
SETTINGS_FILE = "settings.csv"
SEED_EVENTS_FILE = "seed_events.csv"
# The same key as `los.operations.registry.DEMO_NOW_KEY`. This layer does not import the operations.
DEMO_NOW_KEY = "demo_now"
ROLES_FILE = "roles.csv"
_USER_COLUMNS = ["user_id", "display_name", "roles", "party_id"]
_ROLE_COLUMNS = ["role", "label", "read_only", "description", "sort_order"]
_SETTING_COLUMNS = ["key", "value"]
_OPTIONS = ("_source", "_as_of_date", "_verification_status")

ReferenceLoader = Callable[[sqlite3.Connection, Path], None]
_REFERENCE_LOADERS: dict[str, list[ReferenceLoader]] = {}
SeedStep = Callable[[sqlite3.Connection, FactStore], None]
_SEED_STEPS: list[SeedStep] = []


class LoadError(LosError):
    """A seed or reference file is wrong. The message names the file and the line."""


def reference_loader(filename: str) -> Callable[[ReferenceLoader], ReferenceLoader]:
    """Register a function `(conn, path)` that loads the reference file `filename`."""

    def register(function: ReferenceLoader) -> ReferenceLoader:
        _REFERENCE_LOADERS.setdefault(filename, []).append(function)
        return function

    return register


def after_seed(function: SeedStep) -> SeedStep:
    """Register a function `(conn, store)` that `load_seed` calls after the seed rows, in its transaction."""
    if function not in _SEED_STEPS:
        _SEED_STEPS.append(function)
    return function


def load_reference(conn: sqlite3.Connection, reference_dir: str | Path) -> dict[str, int]:
    """Load the code sets and call the registered loaders. Return `{"code_values": n, "files": n}`."""
    root = Path(reference_dir)
    from los.suite_data import project_reference

    repository = Path(__file__).resolve().parents[3]
    if root.resolve() == (repository / "data/reference").resolve():
        project_reference(repository)
    catalog = load_catalog(root)
    count = 0
    files = 0
    with transaction(conn):
        for code_set in catalog.code_sets():
            for value in catalog.codes(code_set):
                conn.execute(
                    "INSERT OR REPLACE INTO code_set (code_set, code, label, external_scheme, external_code,"
                    " sort_order, spec_section) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (
                        value.code_set,
                        value.code,
                        value.label,
                        value.external_scheme,
                        value.external_code,
                        value.sort_order,
                        value.spec_section,
                    ),
                )
                count += 1
        for filename, functions in _REFERENCE_LOADERS.items():
            path = root / filename
            if path.exists():
                for function in functions:
                    function(conn, path)
                files += 1
    return {"code_values": count, "files": files}


def _entity_order(catalog: Catalog) -> list[str]:
    """Return the entity names with each parent before its children."""
    names = {e.entity for e in catalog.entities()}
    order: list[str] = []
    done: set[str] = set()

    def visit(name: str) -> None:
        if name in done:
            return
        done.add(name)
        for column in catalog.entity(name).parents:
            visit(parent_table(column, names))
        order.append(name)

    for entity in catalog.entities():
        visit(entity.entity)
    return order


def _rows(path: Path) -> tuple[list[str], list[tuple[int, dict[str, str]]]]:
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        fields = list(reader.fieldnames or [])
        rows = [(reader.line_num, row) for row in reader]
    return fields, rows


@reference_loader("apor.csv")
def load_apor(conn: sqlite3.Connection, path: Path) -> None:
    """Load the configured APOR rows before the pricing and rules readers run."""
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            conn.execute(
                "INSERT OR REPLACE INTO apor (table_date, rate_type, term_years, apor) VALUES (?, ?, ?, ?)",
                (row["table_date"], row["rate_type"], int(row["term_years"]), row["apor"]),
            )


@reference_loader(ROLES_FILE)
def _load_roles(conn: sqlite3.Connection, path: Path) -> None:
    fields, rows = _rows(path)
    if fields != _ROLE_COLUMNS:
        raise LoadError(f"{path.name}: the columns must be {','.join(_ROLE_COLUMNS)}")
    for line, row in rows:
        if not row["role"] or not row["label"] or row["read_only"] not in ("Y", "N") or not row["sort_order"].isdigit():
            raise LoadError(f"{path.name}:{line}: role, label, read_only (Y or N) and sort_order are required")
        conn.execute(
            "INSERT OR REPLACE INTO app_role (role, label, read_only, description, sort_order) VALUES (?, ?, ?, ?, ?)",
            (row["role"], row["label"], int(row["read_only"] == "Y"), row["description"], int(row["sort_order"])),
        )


def checked_role_catalog(conn: sqlite3.Connection, as_of, *, include_details=False):
    """Return selected role restrictions, or None for an unbound database."""
    from los.suite_data import read_los_setting

    if conn.execute("SELECT 1 FROM rdd_binding WHERE singleton=1").fetchone() is None:
        return None
    selected = read_los_setting(
        conn, "policy.native.role_catalog", as_of, unit="none", selector="recorded_date", value_type="table"
    )
    if selected is None or not isinstance(selected.value, list):
        raise LoadError("The dated role catalog is unavailable.")
    result = {}
    for row in selected.value:
        if (
            not isinstance(row, dict)
            or not isinstance(row.get("role"), str)
            or not row["role"]
            or row["role"] in result
            or row.get("read_only") not in ("Y", "N")
            or not isinstance(row.get("label"), str)
            or not row["label"]
            or not isinstance(row.get("description"), str)
            or not isinstance(row.get("sort_order"), str)
            or not row["sort_order"].isdigit()
        ):
            raise LoadError("The dated role catalog is malformed.")
        result[row["role"]] = dict(row) if include_details else row["read_only"] == "Y"
    return result


def _load_users(conn: sqlite3.Connection, path: Path) -> tuple[list[tuple[str, str]], int]:
    """Load the users. Return the number of rows and `(where, party_id)` of each row that names a party."""
    fields, rows = _rows(path)
    if fields != _USER_COLUMNS:
        raise LoadError(f"{path.name}: the columns must be {','.join(_USER_COLUMNS)}")
    known = {r["role"] for r in conn.execute("SELECT role FROM app_role")}
    links = []
    for line, row in rows:
        roles = row["roles"].split()
        bad = [r for r in roles if r not in known]
        if not row["user_id"] or not row["display_name"] or bad:
            reason = f"unknown role {bad[0]}" if bad else "user_id and display_name are required"
            raise LoadError(f"{path.name}:{line}: {reason}")
        conn.execute(
            "INSERT OR REPLACE INTO app_user (user_id, display_name, roles, party_id) VALUES (?, ?, ?, ?)",
            (row["user_id"], row["display_name"], json.dumps(roles), row["party_id"] or None),
        )
        if row["party_id"]:
            links.append((f"{path.name}:{line}", row["party_id"]))
    return links, len(rows)


def _settings(path: Path) -> list[tuple[str, str]]:
    """Read and check a settings file. The value of `demo_now` is a timestamp with a UTC offset."""
    fields, rows = _rows(path)
    if fields != _SETTING_COLUMNS:
        raise LoadError(f"{path.name}: the columns must be {','.join(_SETTING_COLUMNS)}")
    for line, row in rows:
        if not row["key"] or not row["value"]:
            raise LoadError(f"{path.name}:{line}: key and value are required")
        if row["key"] == DEMO_NOW_KEY:
            try:
                offset = datetime.fromisoformat(row["value"]).utcoffset()
            except ValueError:
                offset = None
            if offset is None:
                raise LoadError(f"{path.name}:{line}: {DEMO_NOW_KEY} must be a timestamp with a UTC offset")
    return [(row["key"], row["value"]) for _, row in rows]


def seed_clock(seed_dir: str | Path) -> datetime | None:
    """Return the demonstration moment of the seed folder, or `None` when no settings file gives it."""
    moment = None
    for path in sorted(Path(seed_dir).glob(f"*/{SETTINGS_FILE}")):
        for key, value in _settings(path):
            if key == DEMO_NOW_KEY:
                moment = datetime.fromisoformat(value)
    return moment


def _load_settings(conn: sqlite3.Connection, path: Path, set_clock: bool) -> None:
    for key, value in _settings(path):
        if key == DEMO_NOW_KEY and not set_clock:
            continue
        conn.execute(
            "INSERT INTO app_setting (key, value) VALUES (?, ?) ON CONFLICT (key) DO UPDATE SET value = excluded.value",
            (key, value),
        )


def _load_entity_file(
    conn: sqlite3.Connection, catalog: Catalog, store: FactStore, path: Path, entity: str, created_at: str
) -> int:
    definition = catalog.entity(entity)
    attributes = {a.attribute for a in catalog.attributes(entity)}
    fields, rows = _rows(path)
    keys = ["id", *definition.parents]
    for column in fields:
        if column not in keys and column not in attributes and column not in _OPTIONS:
            raise LoadError(f"{path.name}:1: '{column}' is not an attribute of {entity}")
    for column in keys:
        if column not in fields:
            raise LoadError(f"{path.name}:1: the column '{column}' is missing")
    for line, row in rows:
        where = f"{path.name}:{line}"
        if not row["id"]:
            raise LoadError(f"{where}: the id is empty")
        source = row.get("_source") or "seed"
        if source not in SOURCES:
            raise LoadError(f"{where}: the source '{source}' is not one of: {', '.join(SOURCES)}")
        names = ["id", *definition.parents, "created_at", "created_by"]
        values = [row[c] for c in keys] + [created_at, SEED_USER]
        try:
            conn.execute(
                f"INSERT INTO {quote_identifier(entity)} ({', '.join(quote_identifier(n) for n in names)}) "
                f"VALUES ({', '.join('?' * len(names))})",
                values,
            )
        except sqlite3.Error as error:
            raise LoadError(f"{where}: {error}") from None
        for name in fields:
            if name in keys or name in _OPTIONS or not row[name]:
                continue
            attr = catalog.attribute(entity, name)
            try:
                value = UNKNOWN if row[name] == UNKNOWN else decode(row[name], attr.type)
                store.set(
                    entity,
                    row["id"],
                    name,
                    value,
                    source=source,
                    collected_by=SEED_USER,
                    as_of_date=row.get("_as_of_date") or None,
                    verification_status=row.get("_verification_status") or "unverified",
                )
            except (FactError, ValueError, InvalidOperation) as error:
                reason = error.message if isinstance(error, FactError) else str(error)
                raise LoadError(f"{where}: {reason}") from None
    return len(rows)


def _load_seed_events(conn: sqlite3.Connection, store: FactStore, path: Path) -> int:
    """Import explicitly dated decision history without firing live workflow handlers."""
    count = 0
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            try:
                if row.get("event_type") != "EV-10":
                    raise ValueError("only EV-10 decision history is supported")
                occurred = datetime.fromisoformat(row["occurred_at"])
                recorded = datetime.fromisoformat(row["recorded_at"])
                if occurred.tzinfo is None or recorded.tzinfo is None or recorded < occurred:
                    raise ValueError("history times need offsets and recorded time cannot precede occurrence")
                payload = json.loads(row["payload"])
                if not isinstance(payload, dict):
                    raise ValueError("decision payload must be an object")
                required = {
                    "decision_id",
                    "decision",
                    "state",
                    "risk_rating",
                    "exposure",
                    "authority_basis",
                    "exceptions",
                    "approved_request_ids",
                    "affected_request_ids",
                    "primary_applicant_ids",
                }
                if (
                    set(payload) != required
                    or type(payload["risk_rating"]) is not int
                    or type(payload["exceptions"]) is not bool
                ):
                    raise ValueError("decision payload has invalid fields")
                amount = Decimal(str(payload["exposure"]))
                if (
                    not amount.is_finite()
                    or amount < 0
                    or not 1 <= payload["risk_rating"] <= 14
                    or payload["decision"] != "deny"
                    or payload["state"] != "denied"
                    or payload["approved_request_ids"]
                ):
                    raise ValueError("only a denial with no approved requests and a valid rating is supported")
                if any(
                    not isinstance(payload[name], list) or any(not isinstance(v, str) or not v for v in payload[name])
                    for name in ("approved_request_ids", "affected_request_ids", "primary_applicant_ids")
                ):
                    raise ValueError("decision scope must contain identifier lists")
                decision_id = payload["decision_id"]
                decision = conn.execute(
                    "SELECT application_id FROM credit_decision WHERE id = ?", (decision_id,)
                ).fetchone()
                if not decision or decision["application_id"] != row["application_id"]:
                    raise ValueError("decision does not belong to the application")
                request_ids = {
                    r["id"]
                    for r in conn.execute(
                        "SELECT id FROM credit_request WHERE application_id = ?", (row["application_id"],)
                    )
                }
                party_ids = {
                    r["party_id"]
                    for r in conn.execute(
                        "SELECT party_id FROM application_party WHERE application_id = ?", (row["application_id"],)
                    )
                }
                if (
                    not set(payload["affected_request_ids"]) <= request_ids
                    or not set(payload["approved_request_ids"]) <= request_ids
                    or not set(payload["primary_applicant_ids"]) <= party_ids
                ):
                    raise ValueError("decision scope contains unrelated parties or requests")
                requested = [
                    store.get("credit_request", request, "requested_amount")
                    for request in payload["affected_request_ids"]
                ]
                if (
                    not requested
                    or any(item is None for item in requested)
                    or amount < sum(item.value for item in requested)
                ):
                    raise ValueError("decision exposure is below its documented request amounts")

                def value(name, decision_id=decision_id):
                    fact = store.get("credit_decision", decision_id, name)
                    return fact.value if fact else None

                if (
                    value("decided_at") != occurred
                    or value("decided_by") != [row["recorded_by"]]
                    or value("authority_basis") != payload["authority_basis"]
                    or value("decision") != payload["decision"]
                    or str(value("risk_rating")) != str(payload["risk_rating"])
                ):
                    raise ValueError("decision history does not match its recorded facts")
                if conn.execute("SELECT 1 FROM app_user WHERE user_id = ?", (row["recorded_by"],)).fetchone() is None:
                    raise ValueError("decision actor is not a known user")
                encoded = json.dumps(payload, sort_keys=True)
                prior = conn.execute(
                    "SELECT occurred_at, recorded_at, recorded_by, payload FROM event WHERE "
                    "application_id = ? AND event_type = 'EV-10' AND json_extract(payload, '$.decision_id') = ?",
                    (row["application_id"], decision_id),
                ).fetchall()
                if prior:
                    if len(prior) != 1 or tuple(prior[0]) != (
                        row["occurred_at"],
                        row["recorded_at"],
                        row["recorded_by"],
                        encoded,
                    ):
                        raise ValueError("decision history conflicts with an existing event")
                    continue
                conn.execute(
                    "INSERT INTO event (application_id, event_type, occurred_at, recorded_at, recorded_by, payload) "
                    "VALUES (?, 'EV-10', ?, ?, ?, ?)",
                    (row["application_id"], row["occurred_at"], row["recorded_at"], row["recorded_by"], encoded),
                )
                count += 1
            except (KeyError, TypeError, ValueError, InvalidOperation) as error:
                raise LoadError(f"{path.name}: invalid decision history: {error}") from error
    return count


def load_seed(
    conn: sqlite3.Connection,
    catalog: Catalog,
    store: FactStore,
    seed_dir: str | Path,
    *,
    settings: bool = False,
    set_clock: bool = True,
) -> dict[str, int]:
    """Load the scenario folders of `seed_dir` in name order. Return `{"users": n, "rows": n}`.

    The settings files change `app_setting` only when `settings` is true (see the module text).
    """
    root = Path(seed_dir)
    order = _entity_order(catalog)
    created_at = store.clock.now().isoformat()
    users = 0
    count = 0
    party_links: list[tuple[str, str]] = []
    with transaction(conn):
        for folder in sorted(p for p in root.iterdir() if p.is_dir()):
            users_file = folder / USERS_FILE
            if users_file.exists():
                links, loaded = _load_users(conn, users_file)
                party_links += links
                users += loaded
            settings_file = folder / SETTINGS_FILE
            if settings and settings_file.exists():
                _load_settings(conn, settings_file, set_clock)
            other = (USERS_FILE, EXPECTED_FILE, SETTINGS_FILE, SEED_EVENTS_FILE)
            known = {p.stem: p for p in folder.glob("*.csv") if p.name not in other}
            for name in known:
                if name not in order:
                    raise LoadError(f"{known[name].name}: '{name}' is not an entity of the catalog")
            for entity in order:
                if entity in known:
                    count += _load_entity_file(conn, catalog, store, known[entity], entity, created_at)
        # The users load before the parties, so the links are checked at the end.
        for where, party_id in party_links:
            if conn.execute("SELECT 1 FROM party WHERE id = ?", (party_id,)).fetchone() is None:
                raise LoadError(f"{where}: there is no party {party_id}")
        for step in _SEED_STEPS:
            step(conn, store)
        for folder in sorted(p for p in root.iterdir() if p.is_dir()):
            event_file = folder / SEED_EVENTS_FILE
            if event_file.exists():
                _load_seed_events(conn, store, event_file)
    return {"users": users, "rows": count}

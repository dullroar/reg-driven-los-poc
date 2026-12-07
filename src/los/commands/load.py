"""The command `los load`: fill the database from the reference files and the seed scenarios."""

from __future__ import annotations

from pathlib import Path

from los.catalog import load_catalog
from los.clock import default_clock
from los.commands.init_db import DEFAULT_REFERENCE
from los.db.connection import connect, default_path
from los.db.loader import load_reference, load_seed
from los.db.schema import init_db
from los.errors import LosError
from los.facts import FactStore
from los.params import load_parameters
from los.runtime import discover

DEFAULT_SEED = Path(__file__).resolve().parents[3] / "data" / "seed"


def register(subparsers) -> None:
    parser = subparsers.add_parser("load", help="load the reference files and the seed scenarios")
    parser.add_argument("--db", default=None, help="path of the database file (default: LOS_DB, else var/los.sqlite3)")
    parser.add_argument("--reference", default=str(DEFAULT_REFERENCE), help="folder of the reference files")
    parser.add_argument("--seed", default=str(DEFAULT_SEED), help="folder of the seed scenarios")
    parser.add_argument("--reset", action="store_true", help="delete the database file and build it again")
    parser.set_defaults(handler=run)


def _has_parties(path: Path) -> bool:
    if not path.exists():
        return False
    conn = connect(path)
    try:
        has_table = conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'party'").fetchone()
        return bool(has_table and conn.execute("SELECT 1 FROM party LIMIT 1").fetchone())
    finally:
        conn.close()


def run(args) -> int:
    path = Path(args.db or default_path())
    if args.reset:
        path.unlink(missing_ok=True)
    elif _has_parties(path):
        print(f"{path}: the database has parties. Use --reset to delete it and load again.")
        return 1
    path.parent.mkdir(parents=True, exist_ok=True)
    catalog = load_catalog(args.reference)
    conn = connect(path)
    try:
        init_db(conn, catalog)
        discover()
        reference = load_reference(conn, args.reference)
        load_parameters(conn, args.reference)
        seed = load_seed(conn, catalog, FactStore(conn, catalog, default_clock()), args.seed)
    except LosError as error:
        print(f"load failed: {error}")
        return 1
    finally:
        conn.close()
    print(f"{path}: {reference['code_values']} code values, {seed['users']} users, {seed['rows']} seed rows")
    return 0

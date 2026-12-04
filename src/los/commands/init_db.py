"""The command `los init-db`: create the database file and its schema."""

from __future__ import annotations

from pathlib import Path

from los.catalog import load_catalog
from los.db.connection import connect, default_path
from los.db.schema import init_db

DEFAULT_REFERENCE = Path(__file__).resolve().parents[3] / "data" / "reference"


def register(subparsers) -> None:
    parser = subparsers.add_parser("init-db", help="create the database file, the tables and the views")
    parser.add_argument("--db", default=None, help="path of the database file (default: LOS_DB, else var/los.sqlite3)")
    parser.add_argument(
        "--reference", default=str(DEFAULT_REFERENCE), help="folder of the catalog files (default: data/reference)"
    )
    parser.set_defaults(handler=run)


def run(args) -> int:
    path = Path(args.db or default_path())
    catalog = load_catalog(args.reference)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = connect(path)
    try:
        counts = init_db(conn, catalog)
    finally:
        conn.close()
    print(f"{path}: {counts['tables']} tables, {counts['views']} views")
    return 0

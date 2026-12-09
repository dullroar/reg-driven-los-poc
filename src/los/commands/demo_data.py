"""The command `los demo-data`: put the demonstration portfolio on a database that `los load` made."""

from __future__ import annotations

from pathlib import Path

from los.db.connection import default_path


def register(subparsers) -> None:
    parser = subparsers.add_parser("demo-data", help="add the demonstration portfolio to a loaded database")
    parser.add_argument("--db", default=None, help="path of the database file (default: LOS_DB, else var/los.sqlite3)")
    parser.set_defaults(handler=run)


def run(args) -> int:
    from los.demo import PortfolioError, run_portfolio

    path = Path(args.db or default_path())
    if not path.is_file():
        print(f"{path}: there is no database. Run `los load` first.")
        return 1
    try:
        saved = run_portfolio(path)
    except PortfolioError as error:
        print(f"demo-data failed: {error}")
        return 1
    print(f"{path}: {len(saved)} demonstration applications")
    return 0

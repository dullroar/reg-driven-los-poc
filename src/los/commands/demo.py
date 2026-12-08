"""The command `los demo`: make the demonstration database when it is absent, then serve the product.

The work is that of the commands `load`, `demo-data` and `serve`. This module calls them.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import os
import secrets
import tempfile
from pathlib import Path

from los.commands import demo_data, load, serve

DEFAULT_DEMO_DB = "var/demo.sqlite3"
KEY_VARIABLE = "LOS_SESSION_KEY"
# The files that SQLite can leave beside a database. SQLite must not apply an old one to a new database.
SIDE_FILES = ("-journal", "-wal", "-shm")


def register(subparsers) -> None:
    parser = subparsers.add_parser("demo", help="make the demonstration database and serve the product")
    parser.add_argument(
        "--db", default=None, help=f"path of the database file (default: LOS_DB, else {DEFAULT_DEMO_DB})"
    )
    parser.add_argument("--host", default="127.0.0.1", help="address to listen on (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="port to listen on (default: 8000)")
    parser.add_argument("--reset", action="store_true", help="make the database again. All work in it is lost")
    parser.add_argument("--prepare-only", action="store_true", help="make the database and the key, then stop")
    parser.set_defaults(handler=run)


def _command(module, *argv: str) -> int:
    """Run the command of a module with its own parser, so that its defaults apply."""
    parser = argparse.ArgumentParser(prog="los")
    module.register(parser.add_subparsers())
    args = parser.parse_args(argv)
    return module.run(args)


def _build(path: Path) -> int:
    """Make the database in a work folder. Move it to `path` only when it is complete.

    Thus a build that stops does not leave a part of a database that the next start would use.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".demo-build-", dir=path.parent) as folder:
        new = Path(folder) / path.name
        # The messages of the two commands name the work folder. Show them only when the build fails.
        messages = io.StringIO()
        with contextlib.redirect_stdout(messages):
            code = _command(load, "load", "--db", str(new)) or _command(demo_data, "demo-data", "--db", str(new))
        if code:
            print(messages.getvalue(), end="")
            return code
        for end in SIDE_FILES:
            path.with_name(path.name + end).unlink(missing_ok=True)
        new.replace(path)
    return 0


def _session_key(path: Path) -> str:
    """Return the key in the file beside the database. Make the file when it is absent or empty."""
    key_file = path.with_name(path.name + ".key")
    if key_file.is_file():
        key = key_file.read_text(encoding="utf-8").strip()
        if key:
            return key
    key = secrets.token_hex(32)
    # `mkstemp` makes a file that only the owner reads. The move keeps that mode.
    handle, new = tempfile.mkstemp(prefix=".demo-key-", dir=key_file.parent)
    with os.fdopen(handle, "w", encoding="utf-8") as file:
        file.write(key)
    os.replace(new, key_file)
    return key


def run(args) -> int:
    path = Path(args.db or os.environ.get("LOS_DB") or DEFAULT_DEMO_DB)
    if args.reset or not path.exists():
        print(f"{path}: making the demonstration database. Wait.", flush=True)
        code = _build(path)
        if code:
            print(f"{path}: the demonstration database was not made.")
            return code
        print(f"{path}: the demonstration database is ready.")
    else:
        print(f"{path}: the database exists. No data changes.")
    # The screens read the key when Python imports them. `serve.run` imports them, so set the key first.
    os.environ[KEY_VARIABLE] = _session_key(path)
    print(f"Open http://{args.host}:{args.port}/start", flush=True)
    if args.prepare_only:
        return 0
    return _command(serve, "serve", "--db", str(path), "--host", args.host, "--port", str(args.port))

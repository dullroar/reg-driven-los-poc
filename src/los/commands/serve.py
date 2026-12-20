"""The command `los serve`: serve the screens and the HTTP API on one port."""

from __future__ import annotations

import contextlib
import os

# A seed for the IDs of the records that the server makes. Only the walks of the job aids set it.
ID_SEED_VARIABLE = "LOS_ID_SEED"


def register(subparsers) -> None:
    parser = subparsers.add_parser("serve", help="serve the screens and the HTTP API")
    parser.add_argument("--db", default=None, help="path of the database file (default: LOS_DB, else var/los.sqlite3)")
    parser.add_argument("--host", default="127.0.0.1", help="address to listen on (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="port to listen on (default: 8000)")
    parser.set_defaults(handler=run)


def run(args) -> int:
    import uvicorn

    from los.types import fixed_ids
    from los.web.app import create_app

    # With a seed, a new record gets the next ID of a fixed sequence. Thus two runs of a walk give the same screens.
    # Use a seed only with a new database: a second server with the same seed gives the same IDs again.
    seed = os.environ.get(ID_SEED_VARIABLE, "").strip()
    with fixed_ids(seed) if seed else contextlib.nullcontext():
        if seed:
            print(f"{ID_SEED_VARIABLE} is set. The IDs of new records come from a fixed sequence.", flush=True)
        uvicorn.run(create_app(args.db), host=args.host, port=args.port)
    return 0

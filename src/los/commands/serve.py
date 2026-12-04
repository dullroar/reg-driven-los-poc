"""The command `los serve`: serve the screens and the HTTP API on one port."""

from __future__ import annotations


def register(subparsers) -> None:
    parser = subparsers.add_parser("serve", help="serve the screens and the HTTP API")
    parser.add_argument("--db", default=None, help="path of the database file (default: LOS_DB, else var/los.sqlite3)")
    parser.add_argument("--host", default="127.0.0.1", help="address to listen on (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="port to listen on (default: 8000)")
    parser.set_defaults(handler=run)


def run(args) -> int:
    import uvicorn

    from los.web.app import create_app

    uvicorn.run(create_app(args.db), host=args.host, port=args.port)
    return 0

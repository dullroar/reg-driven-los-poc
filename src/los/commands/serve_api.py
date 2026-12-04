"""The command `los serve-api`: serve the HTTP API with no screens."""

from __future__ import annotations


def register(subparsers) -> None:
    parser = subparsers.add_parser("serve-api", help="serve the HTTP API with no screens")
    parser.add_argument("--db", default=None, help="path of the database file (default: LOS_DB, else var/los.sqlite3)")
    parser.add_argument("--host", default="127.0.0.1", help="address to listen on (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="port to listen on (default: 8000)")
    parser.set_defaults(handler=run)


def run(args) -> int:
    import uvicorn

    from los.api.app import create_api_app

    uvicorn.run(create_api_app(args.db), host=args.host, port=args.port)
    return 0

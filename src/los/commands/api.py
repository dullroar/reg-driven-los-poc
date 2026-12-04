"""The commands `los api list` and `los api call`: use the operations with no server."""

from __future__ import annotations

import json


def register(subparsers) -> None:
    parser = subparsers.add_parser("api", help="list the operations or call one in this process")
    sub = parser.add_subparsers(dest="api_command", required=True)
    listing = sub.add_parser("list", help="print one line for each operation")
    listing.set_defaults(handler=run_list)
    call = sub.add_parser("call", help="call one operation and print the status and the data")
    call.add_argument("name", help="the operation name, for example system.health")
    call.add_argument("--user", default=None, help="the acting user ID")
    call.add_argument("--path", action="append", default=[], metavar="KEY=VALUE", help="a path parameter")
    call.add_argument("--query", action="append", default=[], metavar="KEY=VALUE", help="a query parameter")
    call.add_argument("--body", default=None, help="the body as a JSON object")
    call.add_argument("--db", default=None, help="path of the database file (default: LOS_DB, else var/los.sqlite3)")
    call.set_defaults(handler=run_call)


def run_list(args) -> int:
    from los.operations import all_operations

    for op in all_operations():
        roles = "no user needed" if op.public else ",".join(op.roles) or "any user"
        print(f"{op.name}  {op.method} /api/v1{op.path}  [{roles}]  {op.summary}")
    return 0


def _pairs(items: list[str]) -> dict[str, str]:
    return dict(item.partition("=")[::2] for item in items)


def run_call(args) -> int:
    from los.operations import BadRequest, call_operation, error_outcome, open_session, parse_body

    try:
        body = parse_body(args.body) if args.body else {}
    except BadRequest as error:
        outcome = error_outcome(400, "bad_request", error.message, fields={})
        print(json.dumps({"status": outcome.status, "data": outcome.data}, indent=2))
        return 1
    with open_session(args.db) as session:
        outcome = call_operation(
            session, args.user, args.name, path=_pairs(args.path), query=_pairs(args.query), body=body
        )
    print(json.dumps({"status": outcome.status, "data": outcome.data}, indent=2))
    return 0 if outcome.ok else 1

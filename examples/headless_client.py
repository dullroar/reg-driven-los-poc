#!/usr/bin/env python3
"""A small client for the HTTP API of the loan origination system. It uses the standard library only.

Run me when: you want to see the API work with no screen, or you need a start for your own client.

The server must run (see `examples/README.md`). Then:

    python3 examples/headless_client.py --url http://127.0.0.1:8000 --user u-officer

The client adds the prefix `/api/v1` and the header `X-LOS-User` to each call. `send` is the transport. The default
sends the call with `urllib`. A test can give another `send` that does not use the network.
"""

from __future__ import annotations

import argparse
import json
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable

PREFIX = "/api/v1"

# send(method, url, headers, body) -> (status, body bytes)
Send = Callable[[str, str, dict[str, str], bytes | None], tuple[int, bytes]]


def urllib_send(method: str, url: str, headers: dict[str, str], body: bytes | None) -> tuple[int, bytes]:
    """The default transport. An HTTP error status is a result, not an exception."""
    request = urllib.request.Request(url, data=body, headers=headers, method=method)  # noqa: S310 - the URL is yours
    try:
        with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()


class LosClient:
    """One user of the API. `get` and `post` return `(status, data)`, where `data` is the decoded JSON."""

    def __init__(self, base_url: str, user: str, send: Send | None = None) -> None:
        self.base_url = base_url.rstrip("/")
        self.user = user
        self.send = send or urllib_send

    def get(self, path: str, **query: str) -> tuple[int, object]:
        url = self._url(path)
        if query:
            url += "?" + urllib.parse.urlencode(query)
        return self._call("GET", url, None)

    def post(self, path: str, body: dict | None = None) -> tuple[int, object]:
        return self._call("POST", self._url(path), json.dumps(body if body is not None else {}).encode())

    def _url(self, path: str) -> str:
        return f"{self.base_url}{PREFIX}{path}"

    def _call(self, method: str, url: str, body: bytes | None) -> tuple[int, object]:
        headers = {"X-LOS-User": self.user, "Accept": "application/json"}
        if body is not None:
            headers["Content-Type"] = "application/json"
        status, raw = self.send(method, url, headers, body)
        return status, json.loads(raw) if raw else None


def first_steps(client: LosClient) -> list[str]:
    """Make the first calls: read the system, list the operations, take an application, add a party, read the
    deadlines. Return one line of text for each call."""
    lines: list[str] = []

    def note(label: str, status: int, text: str) -> None:
        lines.append(f"{label}: {status} {text}")

    status, about = client.get("/about")
    name = about.get("institution_name") if isinstance(about, dict) else about
    note("system.about", status, f"institution {name}")

    status, operations = client.get("/operations")
    count = len(operations["items"]) if isinstance(operations, dict) and "items" in operations else 0
    note("system.operations", status, f"{count} operations")

    status, made = client.post("/applications", {"channel": "in_person"})
    if status != 200 or not isinstance(made, dict):
        note("applications.create", status, json.dumps(made))
        return lines
    application_id = made["application_id"]
    note("applications.create", status, f"application {application_id} is {made['status']}")

    party = {
        "party": {
            "party_kind": "individual",
            "legal_name": "Example Applicant",
            "tax_id": "000-00-0003",
            "tax_id_type": "ssn",
            "date_of_birth": "1990-01-15",
            "citizenship_status": "us_citizen",
        },
        "role": "applicant",
        "liability": "primary",
        "signs_note": True,
    }
    status, added = client.post(f"/applications/{application_id}/parties", party)
    note("applications.add_party", status, json.dumps(added))

    status, deadlines = client.get(f"/applications/{application_id}/deadlines")
    legal = deadlines["legal"] if isinstance(deadlines, dict) else []
    note("deadlines.list", status, f"{len(legal)} legal deadlines")
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Make the first calls to the API of the loan origination system.")
    parser.add_argument("--url", default="http://127.0.0.1:8000", help="the base URL of the server")
    parser.add_argument("--user", default="u-officer", help="the demonstration user, with the role loan_officer")
    args = parser.parse_args(argv)
    for line in first_steps(LosClient(args.url, args.user)):
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

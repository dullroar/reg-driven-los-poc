"""The harness of the system test: an HTTP client, the demonstration users, checks and the result record.

Run me when: I run the system test (see test-cases/README.md). The runner is run.py.

The harness uses the standard library only. It speaks to the API over HTTP, as any client does. It never reads
the database and never imports the product.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field

OFFICER = "u-officer"
UW1 = "u-uw1"
UW2 = "u-uw2"
APPR1 = "u-appr1"
APPR2 = "u-appr2"
CLOSER = "u-closer"
FAUTH = "u-fauth"
FREL = "u-frel"
COMP = "u-comp"
ADMIN = "u-admin"
CSR = "u-csr"
EXAM = "u-exam"
OFFICER2 = "u-officer2"
APPRAISER = "u-appraiser"
# The party of the institution data that the user of the appraiser is linked to.
APPRAISER_PARTY = "inst-party-appraiser"


class CheckFailed(AssertionError):
    """One expected result was not met."""


@dataclass
class Response:
    status: int
    body: object

    @property
    def error(self) -> dict:
        if isinstance(self.body, dict) and isinstance(self.body.get("error"), dict):
            return self.body["error"]
        return {}

    @property
    def blocker_codes(self) -> list[str]:
        return [b["code"] for b in self.error.get("blockers", [])]


class Api:
    """A small HTTP client of /api/v1. It records each call for the result record."""

    def __init__(self, base_url: str):
        self.base = base_url.rstrip("/") + "/api/v1"
        self.calls = 0

    def request(self, method: str, path: str, user: str | None = None, body: object = None, raw: bytes | None = None):
        data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
        headers = {"Content-Type": "application/json"}
        if user:
            headers["X-LOS-User"] = user
        req = urllib.request.Request(self.base + path, data=data, method=method, headers=headers)
        self.calls += 1
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                status, text = resp.status, resp.read()
        except urllib.error.HTTPError as exc:
            status, text = exc.code, exc.read()
        try:
            parsed = json.loads(text) if text else None
        except json.JSONDecodeError:
            parsed = text.decode(errors="replace")
        return Response(status, parsed)

    def get(self, path, user=None):
        return self.request("GET", path, user)

    def post(self, path, body=None, user=None):
        return self.request("POST", path, user, body if body is not None else {})

    def wait_ready(self, seconds: float = 30.0):
        end = time.time() + seconds
        while time.time() < end:
            try:
                if self.get("/health").status == 200:
                    return
            except OSError:
                pass
            time.sleep(0.5)
        raise RuntimeError(f"the API at {self.base} did not answer in {seconds} s")


@dataclass
class Check:
    text: str
    passed: bool
    detail: str = ""


@dataclass
class CaseResult:
    case_id: str
    title: str
    checks: list[Check] = field(default_factory=list)
    observations: list[str] = field(default_factory=list)
    error: str = ""

    @property
    def passed(self) -> bool:
        return not self.error and all(c.passed for c in self.checks)


class Case:
    """The context of one test case. A failed `expect` is recorded; the case continues. `need` stops the case."""

    def __init__(self, api: Api, result: CaseResult):
        self.api = api
        self.result = result

    def expect(self, condition: bool, text: str, detail: object = "") -> bool:
        self.result.checks.append(Check(text, bool(condition), "" if condition else _short(detail)))
        return bool(condition)

    def need(self, condition: bool, text: str, detail: object = ""):
        if not self.expect(condition, text, detail):
            raise CheckFailed(text)

    def note(self, text: str):
        self.result.observations.append(text)

    def ok(self, response: Response, text: str, status: int = 200) -> object:
        """The call must have the status. Return the body."""
        self.need(response.status == status, f"{text} (HTTP {status})", f"HTTP {response.status}: {response.body}")
        return response.body

    def refused(self, response: Response, text: str, status: int, code: str | None = None) -> Response:
        """The call must be refused with the status and the error code."""
        good = response.status == status and (code is None or response.error.get("code") == code)
        self.expect(good, f"{text} (HTTP {status} {code or ''})".rstrip(), f"HTTP {response.status}: {response.body}")
        return response


def _short(detail: object, limit: int = 900) -> str:
    text = detail if isinstance(detail, str) else json.dumps(detail, default=str)
    return text if len(text) <= limit else text[:limit] + " ..."
